"""Cobo Agentic Wallet (CAW) Integration Layer.

Monitors Pact lifecycle events, parses audit logs, and feeds data
into the AgenticTrust reputation pipeline.

Key responsibilities:
    1. Pact Monitoring — track pact create/complete/deny events
    2. Audit Log Ingestion — parse Cobo audit trail for fulfillment proof
    3. Policy Engine Integration — consume Cobo Policy Engine alerts
    4. Pact-to-Reputation bridge — convert pact outcomes to trust signals
"""

import json
import subprocess
from datetime import datetime
from typing import Optional
from uuid import UUID

from agentic_trust.core.models import PactRecord, PactStatus, Review


class CoboIntegration:
    """Integrates with Cobo Agentic Wallet CLI (`caw`) and API.

    Provides a Python-native interface to Cobo CAW operations and
    translates pact events into AgenticTrust data models.
    """

    def __init__(self, caw_bin: str = "caw"):
        self.caw_bin = caw_bin

    # ── Raw CLI Wrappers ──────────────────────────────────────

    def _caw(self, *args) -> dict:
        """Run a caw CLI command and return parsed JSON response."""
        cmd = [self.caw_bin, *args]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            raise RuntimeError(f"caw command failed: {result.stderr}")
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError:
            return {"raw": result.stdout, "stderr": result.stderr}

    # ── Wallet Operations ─────────────────────────────────────

    def get_wallet_info(self) -> dict:
        """Get current wallet profile info."""
        return self._caw("wallet", "current")

    def get_balance(self, chain_id: str = "SETH", address: str = "") -> dict:
        """Get wallet balance."""
        args = ["wallet", "balance", "--chain-id", chain_id]
        if address:
            args.extend(["--address", address])
        return self._caw(*args)

    def is_paired(self) -> bool:
        """Check if wallet is paired with mobile app."""
        try:
            result = self._caw("wallet", "pair-status")
            return result.get("token_status") == "completed"
        except Exception:
            return False

    # ── Pact Operations ───────────────────────────────────────

    def list_pacts(self, status: str = "") -> list[dict]:
        """List pacts, optionally filtered by status."""
        args = ["pact", "list"]
        if status:
            args.extend(["--status", status])
        result = self._caw(*args)
        return result.get("result", [])

    def get_pact(self, pact_id: str) -> dict:
        """Get a single pact's details."""
        return self._caw("pact", "show", "--pact-id", pact_id)

    def submit_pact(
        self,
        intent: str,
        original_intent: str,
        name: str,
        policies: dict,
        completion_conditions: dict,
        execution_plan: str,
        recipe_slugs: list[str] | None = None,
    ) -> dict:
        """Submit a new pact proposal."""
        args = [
            "pact", "submit",
            "--intent", intent,
            "--original-intent", original_intent,
            "--name", name,
            "--policies", json.dumps(policies),
            "--completion-conditions", json.dumps(completion_conditions),
            "--execution-plan", execution_plan,
        ]
        if recipe_slugs:
            args.extend(["--recipe-slugs", *recipe_slugs])
        return self._caw(*args)

    # ── Transaction Operations ────────────────────────────────

    def transfer(
        self,
        pact_id: str,
        token_id: str,
        dst_address: str,
        amount: float,
        request_id: str,
    ) -> dict:
        """Execute a token transfer within an active pact."""
        return self._caw(
            "tx", "transfer",
            "--pact-id", pact_id,
            "--token-id", token_id,
            "--dst-address", dst_address,
            "--amount", str(amount),
            "--request-id", request_id,
        )

    def get_tx(self, tx_id: str = "", request_id: str = "") -> dict:
        """Get transaction status."""
        args = ["tx", "get"]
        if tx_id:
            args.extend(["--tx-id", tx_id])
        if request_id:
            args.extend(["--request-id", request_id])
        return self._caw(*args)

    # ── Pact → PactRecord Conversion ──────────────────────────

    def parse_pact_to_record(
        self,
        pact_data: dict,
        agent_a_uuid: UUID,
        agent_b_uuid: UUID,
    ) -> PactRecord:
        """Convert a raw Cobo pact JSON into a PactRecord.

        Args:
            pact_data: Raw pact JSON from `caw pact show`.
            agent_a_uuid: Client agent UUID (initiator).
            agent_b_uuid: Provider agent UUID (executor).
        """
        status_map = {
            "pending": PactStatus.PENDING,
            "pending_approval": PactStatus.PENDING,
            "active": PactStatus.ACTIVE,
            "completed": PactStatus.COMPLETED,
            "expired": PactStatus.EXPIRED,
            "revoked": PactStatus.REVOKED,
            "rejected": PactStatus.REJECTED,
        }

        raw_status = pact_data.get("status", "pending")
        status = status_map.get(raw_status, PactStatus.PENDING)

        completed_at = None
        if status == PactStatus.COMPLETED:
            completed_at_str = pact_data.get("completed_at")
            if completed_at_str:
                completed_at = datetime.fromisoformat(completed_at_str.replace("Z", "+00:00"))

        return PactRecord(
            pact_id=pact_data.get("pact_id", ""),
            agent_a_uuid=agent_a_uuid,
            agent_b_uuid=agent_b_uuid,
            intent=pact_data.get("intent", ""),
            execution_plan=pact_data.get("execution_plan", ""),
            policies_json=json.dumps(pact_data.get("policies", {})),
            completion_conditions_json=json.dumps(pact_data.get("completion_conditions", {})),
            status=status,
            chain_id=pact_data.get("chain_id", ""),
            amount=float(pact_data.get("amount", 0)),
            token_id=pact_data.get("token_id", ""),
            tx_count=int(pact_data.get("tx_count", 0)),
            completed_at=completed_at,
            denied_count=int(pact_data.get("denied_count", 0)),
        )

    # ── Review Verification ──────────────────────────────────

    def verify_review_proof(self, review: Review) -> bool:
        """Verify that a review is backed by a real Cobo transaction.

        Checks:
            1. The transaction hash exists on Cobo.
            2. The MPC signature is valid (when Cobo provides this API).
            3. The reviewer and reviewee are different agents.

        Returns:
            True if the review is cryptographically valid.
        """
        if not review.cobo_tx_hash:
            return False
        if review.reviewer_uuid == review.reviewee_uuid:
            return False  # Cannot self-review
        if review.rating < 1 or review.rating > 5:
            return False

        # Verify transaction exists on Cobo
        try:
            tx = self._caw("tx", "get", "--tx-id", review.cobo_tx_hash)
            if not tx.get("success"):
                return False
        except Exception:
            return False

        # TODO: MPC signature verification — pending Cobo SDK API
        # For MVP: accept if tx hash is valid
        return True

    # ── Policy Engine Integration ────────────────────────────

    def get_denied_attempts(self, wallet_uuid: str, since_days: int = 30) -> int:
        """Count how many times an agent was denied by the Cobo Policy Engine.

        This query aggregates denial events from pact and transaction history.
        """
        try:
            pacts = self.list_pacts()
            denied = 0
            for pact in pacts:
                # Count completion-condition denials and policy rejections
                if pact.get("status") in ("rejected", "revoked"):
                    denied += 1
                denied += int(pact.get("denied_count", 0))
            return denied
        except Exception:
            return 0

    # ── Chain Metadata ───────────────────────────────────────

    def get_supported_chains(self) -> list[dict]:
        """List all supported chains."""
        result = self._caw("meta", "chains")
        return result.get("result", [])

    def get_tokens(self, chain_id: str) -> list[dict]:
        """List tokens on a given chain."""
        result = self._caw("meta", "tokens", "--chain-ids", chain_id)
        return result.get("result", [])
