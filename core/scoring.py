"""Agent Trust Score (ATS) — Dynamic Reputation Scoring Engine.

Implements the scoring formula from the AgenticTrust whitepaper:

    S = (w₁ × P_fulfillment + w₂ × R_avg + w₃ × log(1 + V_total))
        / (1 + w₄ × D_freq)

Where:
    P_fulfillment = Pact completion rate (0.0–1.0)
    R_avg         = Average review rating (1.0–5.0)
    V_total       = Total transaction volume (USD equivalent)
    D_freq        = Number of policy engine denials / rejections
    w₁–w₄         = Tunable system weights (default: 50, 25, 15, 10)
"""

import math
from uuid import UUID

from .models import TrustScore, PactStatus


class TrustScoreEngine:
    """Computes and caches Agent Trust Scores.

    Default weights (sum = 100):
        w1 = 50  → Pact fulfillment (dominant — objective, on-chain verifiable)
        w2 = 25  → Review rating (subjective but Sybil-resistant via MPC proof)
        w3 = 15  → Volume (log-adjusted to prevent wash trading)
        w4 = 10  → Denial penalty divisor

    These can be tuned via config.
    """

    # Default weights — configurable
    W1_FULFILLMENT = 50.0
    W2_REVIEW_RATING = 25.0
    W3_VOLUME = 15.0
    W4_DENIAL = 10.0

    # Review scale normalization: 1-5 → 0-1
    REVIEW_MAX = 5.0

    def __init__(
        self,
        w1: float = W1_FULFILLMENT,
        w2: float = W2_REVIEW_RATING,
        w3: float = W3_VOLUME,
        w4: float = W4_DENIAL,
    ):
        self.w1 = w1
        self.w2 = w2
        self.w3 = w3
        self.w4 = w4

    def compute(
        self,
        agent_uuid: UUID,
        total_pacts: int,
        completed_pacts: int,
        avg_review_rating: float = 0.0,
        total_volume: float = 0.0,
        denial_count: int = 0,
        total_reviews: int = 0,
    ) -> TrustScore:
        """Compute the ATS for an agent.

        Each component is independently normalized to 0-1, then weighted.
        Final score is 0-100.
        """
        # 1. Pact fulfillment rate (0-1, already normalized)
        p_fulfillment = (completed_pacts / total_pacts) if total_pacts > 0 else 0.0

        # 2. Review rating normalized to 0-1
        r_avg = avg_review_rating
        r_normalized = ((r_avg - 1.0) / (self.REVIEW_MAX - 1.0)) if r_avg >= 1.0 else 0.0

        # 3. Volume normalized: log(1+V) / log(1+V_max)
        # V_max = 1,000,000 USD for normalization (MVP scale)
        v_max = 1_000_000.0
        v_normalized = math.log(1.0 + min(total_volume, v_max)) / math.log(1.0 + v_max)

        # 4. Denial penalty: each denial reduces score additively
        # Max penalty, each denial subtracts w4/10 from the weighted sum
        d_penalty = min(1.0, self.w4 * denial_count / 100.0)

        # Weighted sum (each term normalized 0-1)
        weighted_sum = (
            self.w1 * p_fulfillment
            + self.w2 * r_normalized
            + self.w3 * v_normalized
        )

        # Apply denial penalty
        raw_score = weighted_sum * (1.0 - d_penalty)

        # Scale to 0-100 (max possible: w1 + w2 + w3 = 100 when all terms are 1.0)
        max_possible = self.w1 + self.w2 + self.w3
        score = (raw_score / max_possible) * 100.0

        return TrustScore(
            agent_uuid=agent_uuid,
            score=round(score, 2),
            p_fulfillment=round(p_fulfillment, 4),
            r_avg=round(r_avg, 2),
            v_total=round(total_volume, 2),
            d_freq=denial_count,
            total_pacts=total_pacts,
            completed_pacts=completed_pacts,
            total_reviews=total_reviews,
        )

    def compute_from_pacts(
        self,
        agent_uuid: UUID,
        pacts: list,
        avg_review_rating: float = 0.0,
        denial_count: int = 0,
        total_reviews: int = 0,
    ) -> TrustScore:
        """Compute ATS from a list of PactRecord objects.

        Args:
            agent_uuid: The agent's UUID.
            pacts: List of PactRecord objects where this agent is the provider.
            avg_review_rating: Average review rating (1.0–5.0).
            denial_count: Number of policy engine denials.
            total_reviews: Number of reviews received.
        """
        total_pacts = len(pacts)
        completed_pacts = sum(1 for p in pacts if p.status == PactStatus.COMPLETED)
        total_volume = sum(p.amount for p in pacts if p.status == PactStatus.COMPLETED)

        return self.compute(
            agent_uuid=agent_uuid,
            total_pacts=total_pacts,
            completed_pacts=completed_pacts,
            avg_review_rating=avg_review_rating,
            total_volume=total_volume,
            denial_count=denial_count,
            total_reviews=total_reviews,
        )

    def interpret(self, score: float) -> str:
        """Human-readable interpretation of a trust score."""
        if score >= 90:
            return "🏆 卓越 (Excellent) — 顶级信誉，可执行大额交易"
        elif score >= 75:
            return "✅ 优秀 (Great) — 高履约率，值得信赖"
        elif score >= 60:
            return "👍 良好 (Good) — 基本可靠，小额交易安全"
        elif score >= 40:
            return "⚠️ 一般 (Fair) — 建议小额试水"
        elif score >= 20:
            return "🔴 较差 (Poor) — 高风险，不推荐"
        else:
            return "🚫 不可信 (Untrusted) — 疑似恶意 Agent"
