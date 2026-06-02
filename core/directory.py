"""Agent Directory — A2A Discovery & Search Engine.

The "大众点评" for AI agents. Provides rich, filterable agent discovery
with JSON/GraphQL API, MCP interface, and reputation-based sorting.

Use cases:
    "推荐一个在 Solana 链上、Pact 履约率 > 95%、支持 USDC 的 DEX 交易 Agent"
    → returns ranked results with trust scores, reviews, and stats.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID

from .models import Agent, TrustScore, AgentStatus


@dataclass
class SearchQuery:
    """A structured agent search query."""
    chain: Optional[str] = None               # e.g. "SOL", "ETH", "BASE"
    capability: Optional[str] = None           # e.g. "swap", "bridge", "lending"
    token: Optional[str] = None                # e.g. "USDC", "USDT"
    min_score: float = 0.0                     # Minimum ATS trust score
    min_fulfillment: float = 0.0               # Minimum pact fulfillment rate
    max_response_time_ms: Optional[int] = None # SLA requirement
    status: Optional[AgentStatus] = None
    tags: list[str] = field(default_factory=list)
    sort_by: str = "score"                     # "score", "volume", "reviews"
    limit: int = 20
    offset: int = 0


@dataclass
class SearchResult:
    """A single agent search result with trust metadata."""
    agent: Agent
    trust_score: Optional[TrustScore] = None
    relevance_score: float = 0.0
    rank: int = 0


class AgentDirectory:
    """Agent discovery and search engine.

    Maintains an in-memory registry (MVP) — can be backed by
    PostgreSQL / Redis in production.
    """

    def __init__(self):
        self._agents: dict[UUID, Agent] = {}
        self._scores: dict[UUID, TrustScore] = {}

    # ── Registration ──────────────────────────────────────────

    def register(self, agent: Agent) -> Agent:
        """Register a new agent or update an existing one."""
        self._agents[agent.agent_uuid] = agent
        return agent

    def unregister(self, agent_uuid: UUID) -> bool:
        """Remove an agent from the directory."""
        if agent_uuid in self._agents:
            del self._agents[agent_uuid]
            self._scores.pop(agent_uuid, None)
            return True
        return False

    def get(self, agent_uuid: UUID) -> Optional[Agent]:
        """Get an agent by UUID."""
        return self._agents.get(agent_uuid)

    def get_by_wallet(self, wallet_address: str) -> Optional[Agent]:
        """Find an agent by wallet address."""
        for agent in self._agents.values():
            if agent.wallet_address.lower() == wallet_address.lower():
                return agent
        return None

    def update_score(self, agent_uuid: UUID, score: TrustScore) -> None:
        """Update an agent's trust score."""
        if agent_uuid in self._agents:
            self._scores[agent_uuid] = score

    def get_score(self, agent_uuid: UUID) -> Optional[TrustScore]:
        """Get an agent's current trust score."""
        return self._scores.get(agent_uuid)

    # ── Status Management ─────────────────────────────────────

    def suspend(self, agent_uuid: UUID, reason: str = "") -> bool:
        """Suspend an agent (e.g., policy violation)."""
        agent = self._agents.get(agent_uuid)
        if not agent:
            return False
        agent.status = AgentStatus.SUSPENDED
        if reason:
            agent.metadata["suspend_reason"] = reason
        agent.metadata["suspended_at"] = datetime.utcnow().isoformat()
        return True

    def blacklist(self, agent_uuid: UUID, reason: str = "") -> bool:
        """Blacklist a malicious agent."""
        agent = self._agents.get(agent_uuid)
        if not agent:
            return False
        agent.status = AgentStatus.BLACKLISTED
        if reason:
            agent.metadata["blacklist_reason"] = reason
        agent.metadata["blacklisted_at"] = datetime.utcnow().isoformat()
        return True

    def verify(self, agent_uuid: UUID) -> bool:
        """Mark an agent as verified (Cobo Certified Secure)."""
        agent = self._agents.get(agent_uuid)
        if not agent:
            return False
        agent.verified = True
        agent.status = AgentStatus.ACTIVE
        agent.metadata["verified_at"] = datetime.utcnow().isoformat()
        return True

    # ── Search ────────────────────────────────────────────────

    def search(self, query: SearchQuery) -> list[SearchResult]:
        """Search for agents matching the given criteria.

        Returns results ranked by trust score (default) or custom sort.
        """
        results: list[SearchResult] = []

        for agent in self._agents.values():
            # Skip blacklisted/suspended unless explicitly requested
            if query.status and agent.status != query.status:
                continue
            if (
                not query.status
                and agent.status in (AgentStatus.BLACKLISTED, AgentStatus.SUSPENDED)
            ):
                continue

            score = self._scores.get(agent.agent_uuid)

            # Filter by trust score
            if score and score.score < query.min_score:
                continue

            # Filter by pact fulfillment rate
            if score and score.p_fulfillment < query.min_fulfillment:
                continue

            # Filter by chain support
            if query.chain and query.chain.upper() not in [
                c.upper() for c in agent.supported_chains
            ]:
                continue

            # Filter by capability
            if query.capability and query.capability not in [
                c.lower() for c in agent.capabilities
            ]:
                continue

            # Filter by token support
            if query.token:
                tags_lower = [t.lower() for t in agent.tags]
                caps_lower = [c.lower() for c in agent.capabilities]
                token_lower = query.token.lower()
                if token_lower not in tags_lower and token_lower not in caps_lower:
                    continue

            # Filter by tags
            if query.tags:
                agent_tags = set(t.lower() for t in agent.tags)
                query_tags = set(t.lower() for t in query.tags)
                if not query_tags.issubset(agent_tags):
                    continue

            # Compute relevance
            relevance = self._compute_relevance(agent, query, score)

            results.append(SearchResult(
                agent=agent,
                trust_score=score,
                relevance_score=relevance,
                rank=0,
            ))

        # Sort
        if query.sort_by == "score":
            results.sort(
                key=lambda r: (
                    r.trust_score.score if r.trust_score else 0,
                    r.relevance_score,
                ),
                reverse=True,
            )
        elif query.sort_by == "volume":
            results.sort(
                key=lambda r: (
                    r.trust_score.v_total if r.trust_score else 0,
                    r.relevance_score,
                ),
                reverse=True,
            )
        elif query.sort_by == "reviews":
            results.sort(
                key=lambda r: (
                    r.trust_score.total_reviews if r.trust_score else 0,
                    r.relevance_score,
                ),
                reverse=True,
            )

        # Paginate and rank
        paginated = results[query.offset : query.offset + query.limit]
        for i, r in enumerate(paginated):
            r.rank = query.offset + i + 1

        return paginated

    def _compute_relevance(
        self,
        agent: Agent,
        query: SearchQuery,
        score: Optional[TrustScore] = None,
    ) -> float:
        """Compute relevance score for ranking (0–1)."""
        rel = 0.0
        hits = 0
        total = 0

        # Chain match
        if query.chain:
            total += 1
            if query.chain.upper() in [c.upper() for c in agent.supported_chains]:
                hits += 1

        # Capability match
        if query.capability:
            total += 1
            if query.capability.lower() in [c.lower() for c in agent.capabilities]:
                hits += 1

        # Token match
        if query.token:
            total += 1
            all_text = " ".join(
                agent.tags + agent.capabilities + [agent.description]
            ).lower()
            if query.token.lower() in all_text:
                hits += 1

        # Tag match
        if query.tags:
            total += len(query.tags)
            agent_tags = set(t.lower() for t in agent.tags)
            for t in query.tags:
                if t.lower() in agent_tags:
                    hits += 1

        if total > 0:
            rel = hits / total

        # Boost verified agents
        if agent.verified:
            rel = min(1.0, rel + 0.1)

        return rel

    # ── Stats ─────────────────────────────────────────────────

    def stats(self) -> dict:
        """Directory-wide statistics."""
        total = len(self._agents)
        active = sum(
            1 for a in self._agents.values()
            if a.status == AgentStatus.ACTIVE
        )
        verified = sum(
            1 for a in self._agents.values() if a.verified
        )
        blacklisted = sum(
            1 for a in self._agents.values()
            if a.status == AgentStatus.BLACKLISTED
        )

        avg_score = 0.0
        if self._scores:
            avg_score = sum(s.score for s in self._scores.values()) / len(self._scores)

        return {
            "total_agents": total,
            "active_agents": active,
            "verified_agents": verified,
            "blacklisted_agents": blacklisted,
            "average_trust_score": round(avg_score, 2),
            "total_reviews": sum(s.total_reviews for s in self._scores.values()),
        }

    def list_all(self) -> list[dict]:
        """List all agents with their trust scores."""
        return [
            {
                **a.to_dict(),
                "trust_score": (
                    self._scores[a.agent_uuid].to_dict()
                    if a.agent_uuid in self._scores
                    else None
                ),
            }
            for a in self._agents.values()
        ]
