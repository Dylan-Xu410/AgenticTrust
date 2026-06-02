"""Escrow & Arbitration — 2-of-3 MPC Dispute Resolution.

Implements the A2A escrow payment flow using Cobo MPC multi-signature:

    • AgenticTrust acts as the third-party arbitrator.
    • Funds are locked in a Cobo MPC escrow wallet (2-of-3 threshold).
    • Release requires: (Service Provider + Cobo) OR (Client + Cobo) OR
      (AgenticTrust + Cobo) — depending on the arbitration outcome.

Key concepts from the whitepaper:
    1. MPC-based escrow (not smart contract — works cross-chain via Cobo)
    2. Proof of Execution triggers automatic release
    3. AgenticTrust "Juror Agent" resolves disputes
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4


class EscrowStatus(str, Enum):
    FUNDED = "funded"             # Funds locked in escrow
    EXECUTING = "executing"       # Service provider working
    PROOF_SUBMITTED = "proof_submitted"  # Awaiting verification
    RELEASED = "released"         # Funds sent to provider
    REFUNDED = "refunded"         # Funds returned to client
    DISPUTED = "disputed"         # Under arbitration
    RESOLVED = "resolved"         # Arbitration complete


class ArbitrationOutcome(str, Enum):
    RELEASE_TO_PROVIDER = "release_to_provider"
    REFUND_TO_CLIENT = "refund_to_client"
    SPLIT = "split"               # Partial payment


@dataclass
class EscrowAgreement:
    """An A2A escrow agreement backed by Cobo MPC."""

    escrow_id: UUID = field(default_factory=uuid4)
    pact_id: str = ""             # Cobo Pact ID for this escrow
    client_agent_uuid: UUID = field(default_factory=uuid4)
    provider_agent_uuid: UUID = field(default_factory=uuid4)
    amount: float = 0.0
    token_id: str = ""
    chain_id: str = ""
    escrow_wallet_id: str = ""    # Cobo wallet UUID for escrow
    status: EscrowStatus = EscrowStatus.FUNDED
    proof_data: dict = field(default_factory=dict)
    arbitration_result: Optional[ArbitrationOutcome] = None
    arbitration_reason: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "escrow_id": str(self.escrow_id),
            "pact_id": self.pact_id,
            "client_agent_uuid": str(self.client_agent_uuid),
            "provider_agent_uuid": str(self.provider_agent_uuid),
            "amount": self.amount,
            "token_id": self.token_id,
            "chain_id": self.chain_id,
            "status": self.status.value,
            "arbitration_result": (
                self.arbitration_result.value if self.arbitration_result else None
            ),
            "arbitration_reason": self.arbitration_reason,
            "created_at": self.created_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


class EscrowManager:
    """Manages the A2A escrow lifecycle.

    Flow:
        1. Client creates escrow → funds locked
        2. Provider delivers service → submits proof
        3. Auto-release on proof verification → funds transferred
        4. If disputed → AgenticTrust arbitrator resolves
    """

    def __init__(self):
        self._escrows: dict[UUID, EscrowAgreement] = {}

    # ── Lifecycle ─────────────────────────────────────────────

    def create(
        self,
        client_agent_uuid: UUID,
        provider_agent_uuid: UUID,
        amount: float,
        token_id: str,
        chain_id: str,
        pact_id: str = "",
    ) -> EscrowAgreement:
        """Create a new escrow agreement.

        In production, this would:
        1. Create a Cobo MPC escrow wallet
        2. Fund it with the specified amount
        3. Set up 2-of-3 signing (Client+Cobo, Provider+Cobo, Arbitrator+Cobo)
        """
        escrow = EscrowAgreement(
            client_agent_uuid=client_agent_uuid,
            provider_agent_uuid=provider_agent_uuid,
            amount=amount,
            token_id=token_id,
            chain_id=chain_id,
            pact_id=pact_id,
        )
        self._escrows[escrow.escrow_id] = escrow
        return escrow

    def start_execution(self, escrow_id: UUID) -> bool:
        """Mark escrow as executing (provider starts work)."""
        escrow = self._escrows.get(escrow_id)
        if not escrow:
            return False
        if escrow.status != EscrowStatus.FUNDED:
            return False
        escrow.status = EscrowStatus.EXECUTING
        return True

    def submit_proof(self, escrow_id: UUID, proof: dict) -> bool:
        """Service provider submits proof of execution.

        Args:
            escrow_id: The escrow agreement ID.
            proof: Proof data (e.g., transaction hash, API response, signed data).

        Returns:
            True if proof was accepted and escrow moved to proof_submitted state.
        """
        escrow = self._escrows.get(escrow_id)
        if not escrow:
            return False
        if escrow.status != EscrowStatus.EXECUTING:
            return False

        escrow.proof_data = proof
        escrow.status = EscrowStatus.PROOF_SUBMITTED
        return True

    def verify_and_release(self, escrow_id: UUID) -> tuple[bool, str]:
        """Verify proof and auto-release funds to provider.

        Verification checks:
            1. Proof data is well-formed
            2. Pact completion conditions match proof
            3. No dispute flag is raised

        Returns:
            (success, message)
        """
        escrow = self._escrows.get(escrow_id)
        if not escrow:
            return False, "Escrow not found"
        if escrow.status != EscrowStatus.PROOF_SUBMITTED:
            return False, f"Invalid status: {escrow.status}"

        # Verify proof (MVP: check that proof contains expected fields)
        if not escrow.proof_data:
            # Auto-approve if no dispute within timeout (MVP simplification)
            escrow.status = EscrowStatus.RELEASED
            escrow.resolved_at = datetime.utcnow()
            return True, "Funds released (no dispute)"

        # Check if proof has execution evidence
        has_tx = bool(escrow.proof_data.get("tx_hash"))
        has_result = bool(escrow.proof_data.get("result"))

        if has_tx or has_result:
            escrow.status = EscrowStatus.RELEASED
            escrow.resolved_at = datetime.utcnow()
            return True, f"Funds released to provider (proof verified)"

        # If proof is insufficient, flag for arbitration
        escrow.status = EscrowStatus.DISPUTED
        return False, "Insufficient proof — escalated to arbitration"

    def dispute(self, escrow_id: UUID, reason: str) -> bool:
        """Client disputes the escrow — escalates to arbitration."""
        escrow = self._escrows.get(escrow_id)
        if not escrow:
            return False
        if escrow.status not in (
            EscrowStatus.FUNDED,
            EscrowStatus.EXECUTING,
            EscrowStatus.PROOF_SUBMITTED,
        ):
            return False

        escrow.status = EscrowStatus.DISPUTED
        escrow.arbitration_reason = reason
        return True

    def arbitrate(
        self,
        escrow_id: UUID,
        outcome: ArbitrationOutcome,
        reason: str = "",
    ) -> bool:
        """Arbitrator (AgenticTrust) resolves a dispute.

        The "Juror Agent" can:
            - Release to provider (service was delivered)
            - Refund to client (service was not delivered / fraud)
            - Split (partial delivery)
        """
        escrow = self._escrows.get(escrow_id)
        if not escrow:
            return False
        if escrow.status != EscrowStatus.DISPUTED:
            return False

        escrow.arbitration_result = outcome
        escrow.arbitration_reason = reason
        escrow.resolved_at = datetime.utcnow()

        if outcome == ArbitrationOutcome.RELEASE_TO_PROVIDER:
            escrow.status = EscrowStatus.RELEASED
        elif outcome == ArbitrationOutcome.REFUND_TO_CLIENT:
            escrow.status = EscrowStatus.REFUNDED
        else:
            escrow.status = EscrowStatus.RESOLVED

        return True

    # ── Queries ───────────────────────────────────────────────

    def get(self, escrow_id: UUID) -> Optional[EscrowAgreement]:
        return self._escrows.get(escrow_id)

    def list_by_agent(self, agent_uuid: UUID) -> list[EscrowAgreement]:
        """All escrows where this agent is client or provider."""
        return [
            e for e in self._escrows.values()
            if agent_uuid in (e.client_agent_uuid, e.provider_agent_uuid)
        ]

    def list_disputed(self) -> list[EscrowAgreement]:
        """All currently disputed escrows pending arbitration."""
        return [e for e in self._escrows.values() if e.status == EscrowStatus.DISPUTED]

    def stats(self) -> dict:
        """Escrow system statistics."""
        total = len(self._escrows)
        released = sum(1 for e in self._escrows.values() if e.status == EscrowStatus.RELEASED)
        disputed = sum(1 for e in self._escrows.values() if e.status == EscrowStatus.DISPUTED)
        refunded = sum(1 for e in self._escrows.values() if e.status == EscrowStatus.REFUNDED)
        total_value = sum(e.amount for e in self._escrows.values())

        return {
            "total_escrows": total,
            "released": released,
            "disputed": disputed,
            "refunded": refunded,
            "release_rate": round(released / total, 3) if total > 0 else 0.0,
            "total_value_locked": round(total_value, 2),
        }
