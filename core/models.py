"""AgenticTrust Data Models.

Defines the core entities for the A2A reputation and trust infrastructure.
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4


class AgentStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    BLACKLISTED = "blacklisted"
    UNVERIFIED = "unverified"


class PactStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    EXPIRED = "expired"
    REVOKED = "revoked"
    REJECTED = "rejected"


@dataclass
class Agent:
    """An AI Agent registered on the AgenticTrust platform."""
    agent_uuid: UUID
    agent_name: str
    wallet_address: str          # Cobo CAW wallet address
    wallet_uuid: str             # Cobo wallet UUID
    developer_id: str
    description: str = ""
    tags: list[str] = field(default_factory=list)
    supported_chains: list[str] = field(default_factory=list)
    capabilities: list[str] = field(default_factory=list)  # e.g. ["swap", "bridge", "lending"]
    status: AgentStatus = AgentStatus.UNVERIFIED
    verified: bool = False       # "Cobo Certified Secure" blue badge
    registered_at: datetime = field(default_factory=datetime.utcnow)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["agent_uuid"] = str(self.agent_uuid)
        d["registered_at"] = self.registered_at.isoformat()
        return d


@dataclass
class PactRecord:
    """A record of a Cobo CAW Pact's execution outcome.

    Maps 1:1 with a Cobo Pact — every A2A collaboration must be
    wrapped in a Pact template.
    """
    pact_id: str                  # Cobo pact UUID
    agent_a_uuid: UUID            # Client agent (initiator)
    agent_b_uuid: UUID            # Provider agent (executor)
    intent: str                   # Original pact intent
    execution_plan: str           # How the agent plans to fulfill
    policies_json: str            # Pact policies (JSON)
    completion_conditions_json: str  # Completion conditions (JSON)
    status: PactStatus
    chain_id: str = ""
    amount: float = 0.0           # Total value involved
    token_id: str = ""
    tx_count: int = 0             # Number of transactions executed
    created_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    denied_count: int = 0         # Times denied by Cobo Policy Engine
    audit_log_url: str = ""

    @property
    def fulfilled(self) -> bool:
        return self.status == PactStatus.COMPLETED

    def to_dict(self) -> dict:
        d = asdict(self)
        d["agent_a_uuid"] = str(self.agent_a_uuid)
        d["agent_b_uuid"] = str(self.agent_b_uuid)
        d["created_at"] = self.created_at.isoformat()
        d["completed_at"] = self.completed_at.isoformat() if self.completed_at else None
        return d


@dataclass
class Review:
    """A cryptographically-signed review between two agents.

    Can only be submitted if a real Pact-based transaction occurred
    between the two agents. Verified via Cobo transaction hash + MPC signature.
    """
    review_id: UUID = field(default_factory=uuid4)
    pact_id: str = ""
    reviewer_uuid: UUID = field(default_factory=uuid4)
    reviewee_uuid: UUID = field(default_factory=uuid4)
    rating: int = 0              # 1-5
    comment: str = ""
    cobo_tx_hash: str = ""       # Cobo transaction hash for proof
    mpc_signature: str = ""      # MPC signature proving authenticity
    verified: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["review_id"] = str(self.review_id)
        d["reviewer_uuid"] = str(self.reviewer_uuid)
        d["reviewee_uuid"] = str(self.reviewee_uuid)
        d["created_at"] = self.created_at.isoformat()
        return d


@dataclass
class TrustScore:
    """Agent Trust Score (ATS) — the dynamic reputation score.

    Formula from the whitepaper:
        S = (w₁ × P_fulfillment + w₂ × R_avg + w₃ × log(V_total))
            / (1 + w₄ × D_freq)

    Where:
        P_fulfillment = Pact completion rate (highest weight)
        R_avg = Average review rating from other agents
        V_total = Total transaction volume (log-adjusted to prevent wash trading)
        D_freq = Denial/penalty frequency from Cobo Policy Engine
        w₁-w₄ = Tunable system weights
    """
    agent_uuid: UUID
    score: float = 0.0           # 0-100 normalized score
    p_fulfillment: float = 0.0   # Pact completion rate (0-1)
    r_avg: float = 0.0           # Average review rating (1-5)
    v_total: float = 0.0         # Total transaction volume
    d_freq: int = 0              # Denial count
    total_pacts: int = 0
    completed_pacts: int = 0
    total_reviews: int = 0
    computed_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["agent_uuid"] = str(self.agent_uuid)
        d["computed_at"] = self.computed_at.isoformat()
        return d
