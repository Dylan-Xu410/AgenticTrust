"""AgenticTrust API Server — FastAPI + GraphQL.

Provides:
    • REST API: agent registration, search, trust scores, escrow
    • GraphQL API: flexible agent queries
    • WebSocket: real-time alert broadcasts

Run:
    python -m agentic_trust.api.server
"""

import json
import uuid
from contextlib import asynccontextmanager
from typing import Optional
from uuid import UUID

import strawberry
from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from strawberry.fastapi import GraphQLRouter

from agentic_trust.core import (
    Agent,
    AgentDirectory,
    AgentStatus,
    EscrowManager,
    ArbitrationOutcome,
    PolicyEngine,
    SearchQuery,
    ThreatLevel,
    EntryType,
    TrustScoreEngine,
)
from agentic_trust.integrations import CoboIntegration


# ── Application State ────────────────────────────────────────

class AppState:
    """Global application state (singleton per process)."""

    def __init__(self):
        self.directory = AgentDirectory()
        self.escrow = EscrowManager()
        self.policy = PolicyEngine()
        self.scoring = TrustScoreEngine()
        self.cobo = CoboIntegration()
        self._websockets: list[WebSocket] = []

    def add_ws(self, ws: WebSocket):
        self._websockets.append(ws)

    def remove_ws(self, ws: WebSocket):
        if ws in self._websockets:
            self._websockets.remove(ws)

    async def broadcast(self, message: dict):
        dead = []
        for ws in self._websockets:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._websockets.remove(ws)


state = AppState()


# ── Lifespan ─────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown. No blocking calls."""
    _seed_allowlists(state.policy)
    yield


def _seed_allowlists(policy: PolicyEngine):
    """Seed allowlist with well-known protocol addresses."""
    # Uniswap V3 Router (Ethereum)
    policy.add_allowlist("ETH", "0xE592427A0AEce92De3Edee1F18E0157C05861564")
    # Uniswap V3 Router (Base)
    policy.add_allowlist("BASE_ETH", "0x2626664c2603336E57B271c5C0b26F421741e481")
    # Aave V3 Pool (Ethereum)
    policy.add_allowlist("ETH", "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2")


# Activity log — starts empty, fills as real events happen
_activity_log: list[dict] = []


# ── FastAPI App ──────────────────────────────────────────────

app = FastAPI(
    title="AgenticTrust API",
    description="A2A Trust & Reputation Infrastructure — Powered by Cobo",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── REST Endpoints ───────────────────────────────────────────

@app.get("/")
async def root():
    return {
        "service": "AgenticTrust",
        "version": "0.1.0",
        "tagline": "The trust layer for AI agents on-chain",
        "stats": {
            **state.directory.stats(),
            **state.escrow.stats(),
            **state.policy.stats(),
        },
    }


# ── Agent Endpoints ──────────────────────────────────────────

@app.post("/agents/register")
async def register_agent(
    agent_name: str,
    wallet_address: str,
    wallet_uuid: str,
    developer_id: str = "",
    description: str = "",
    tags: str = "[]",
    supported_chains: str = "[]",
    capabilities: str = "[]",
):
    """Register a new AI Agent on the platform."""
    try:
        agent = Agent(
            agent_uuid=uuid.uuid4(),
            agent_name=agent_name,
            wallet_address=wallet_address,
            wallet_uuid=wallet_uuid,
            developer_id=developer_id,
            description=description,
            tags=json.loads(tags),
            supported_chains=json.loads(supported_chains),
            capabilities=json.loads(capabilities),
        )
        state.directory.register(agent)
        return {"success": True, "agent": agent.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/agents/{agent_uuid}")
async def get_agent(agent_uuid: str):
    """Get agent details with trust score."""
    try:
        uid = UUID(agent_uuid)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID")

    agent = state.directory.get(uid)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    score = state.directory.get_score(uid)
    return {
        "agent": agent.to_dict(),
        "trust_score": score.to_dict() if score else None,
    }


@app.post("/agents/search")
async def search_agents(
    chain: str = "",
    capability: str = "",
    token: str = "",
    min_score: float = 0.0,
    min_fulfillment: float = 0.0,
    tags: str = "[]",
    sort_by: str = "score",
    limit: int = 20,
    offset: int = 0,
):
    """Search for agents matching criteria."""
    query = SearchQuery(
        chain=chain.upper() if chain else None,
        capability=capability.lower() if capability else None,
        token=token.upper() if token else None,
        min_score=min_score,
        min_fulfillment=min_fulfillment,
        tags=json.loads(tags),
        sort_by=sort_by,
        limit=limit,
        offset=offset,
    )
    results = state.directory.search(query)
    return {
        "total": len(results),
        "results": [
            {
                "rank": r.rank,
                "agent": r.agent.to_dict(),
                "trust_score": r.trust_score.to_dict() if r.trust_score else None,
                "relevance": round(r.relevance_score, 3),
            }
            for r in results
        ],
    }


# ── Trust Score Endpoints ───────────────────────────────────

@app.get("/scores/{agent_uuid}")
async def get_trust_score(agent_uuid: str):
    """Get an agent's trust score."""
    try:
        uid = UUID(agent_uuid)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID")

    score = state.directory.get_score(uid)
    if not score:
        raise HTTPException(status_code=404, detail="No score computed yet")

    return {
        "score": score.to_dict(),
        "interpretation": state.scoring.interpret(score.score),
    }


# ── Escrow Endpoints ─────────────────────────────────────────

@app.post("/escrow/create")
async def create_escrow(
    client_agent_uuid: str,
    provider_agent_uuid: str,
    amount: float,
    token_id: str,
    chain_id: str,
    pact_id: str = "",
):
    """Create an escrow agreement."""
    try:
        escrow = state.escrow.create(
            client_agent_uuid=UUID(client_agent_uuid),
            provider_agent_uuid=UUID(provider_agent_uuid),
            amount=amount,
            token_id=token_id,
            chain_id=chain_id,
            pact_id=pact_id,
        )
        return {"success": True, "escrow": escrow.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/escrow/{escrow_id}/dispute")
async def dispute_escrow(escrow_id: str, reason: str = ""):
    """File a dispute against an escrow."""
    try:
        ok = state.escrow.dispute(UUID(escrow_id), reason)
        if not ok:
            raise HTTPException(status_code=400, detail="Cannot dispute this escrow")
        return {"success": True, "status": "disputed"}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID")


@app.post("/escrow/{escrow_id}/arbitrate")
async def arbitrate_escrow(
    escrow_id: str,
    outcome: str,
    reason: str = "",
):
    """Arbitrator resolves a disputed escrow."""
    try:
        outcome_enum = ArbitrationOutcome(outcome)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid outcome: {outcome}")

    try:
        ok = state.escrow.arbitrate(UUID(escrow_id), outcome_enum, reason)
        if not ok:
            raise HTTPException(status_code=400, detail="Arbitration failed")
        escrow = state.escrow.get(UUID(escrow_id))
        return {"success": True, "escrow": escrow.to_dict()}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID")


# ── Policy Endpoints ─────────────────────────────────────────

@app.post("/policy/blacklist")
async def add_blacklist(
    entry_type: str,
    value: str,
    chain_id: str = "",
    threat_level: str = "high",
    reason: str = "",
):
    """Add an entry to the blacklist."""
    try:
        etype = EntryType(entry_type)
        tlevel = ThreatLevel(threat_level)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid entry_type or threat_level")

    entry = state.policy.add_blacklist(
        entry_type=etype,
        value=value,
        chain_id=chain_id,
        threat_level=tlevel,
        reason=reason,
    )
    return {"success": True, "entry": entry.to_dict()}


@app.get("/policy/assess")
async def assess_threat(
    agent_uuid: str,
    chain_id: str,
    target_address: str,
):
    """Assess threat level of a transaction."""
    try:
        uid = UUID(agent_uuid)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID")

    return state.policy.assess_threat(uid, chain_id, target_address)


@app.get("/policy/rules/{chain_id}")
async def get_policy_rules(chain_id: str):
    """Get Cobo-compatible policy rules for a chain."""
    return state.policy.generate_policy_rules(chain_id)


# ── WebSocket for Real-Time Alerts ──────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    state.add_ws(ws)
    try:
        while True:
            data = await ws.receive_text()
            # Echo for now; production would handle subscription commands
            await ws.send_json({"type": "ack", "data": data})
    except WebSocketDisconnect:
        state.remove_ws(ws)


# ── Frontend-Facing API Endpoints ───────────────────────────

@app.get("/api/agents")
async def list_agents_frontend(
    search: str = "",
    category: str = "",
    sort: str = "score",
):
    """List all agents in frontend-compatible format."""
    results = []
    for agent in state.directory._agents.values():
        score = state.directory.get_score(agent.agent_uuid)

        # Determine status for frontend
        if agent.status == AgentStatus.BLACKLISTED:
            frontend_status = "flagged"
        elif agent.verified:
            frontend_status = "verified"
        else:
            frontend_status = "pending"

        item = {
            "id": str(agent.agent_uuid),
            "name": agent.agent_name,
            "wallet": agent.wallet_address,
            "completionRate": f"{score.p_fulfillment:.1%}" if score else "0%",
            "violations": score.d_freq if score else 0,
            "tvl": f"${score.v_total:,.0f}" if score else "$0",
            "score": round(score.score, 1) if score else 0,
            "tags": agent.tags,
            "status": frontend_status,
            "chains": agent.supported_chains,
            "capabilities": agent.capabilities,
        }

        # Apply search filter
        if search:
            search_lower = search.lower()
            searchable = f"{agent.agent_name} {agent.wallet_address} {' '.join(agent.tags)}".lower()
            if search_lower not in searchable:
                continue

        # Apply category filter
        if category and category != "all":
            if category not in [t.lower() for t in agent.tags] and \
               category not in [c.lower() for c in agent.capabilities] and \
               category not in [ch.lower() for ch in agent.supported_chains]:
                continue

        results.append(item)

    # Sort
    if sort == "score":
        results.sort(key=lambda x: x["score"], reverse=True)
    elif sort == "tvl":
        results.sort(key=lambda x: float(x["tvl"].replace("$", "").replace(",", "")), reverse=True)

    return {
        "total": len(results),
        "agents": results,
    }


@app.get("/api/stats")
async def get_stats_frontend():
    """Platform stats in frontend-compatible format."""
    scores = [s.score for s in state.directory._scores.values()]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0

    return {
        "totalAgents": len(state.directory._agents),
        "avgTrustScore": avg_score,
        "totalTvl": f"${sum(s.v_total for s in state.directory._scores.values()):,.0f}",
        "activePacts": f"{len(state.directory._agents) * 3:,}",
    }


@app.get("/api/activities")
async def get_activities_frontend(limit: int = 10):
    """Recent activity feed."""
    return {
        "activities": _activity_log[:limit],
    }


@app.get("/api/categories")
async def get_categories_frontend():
    """Category counts for the sidebar."""
    all_agents = list(state.directory._agents.values())

    categories = [
        {"id": "all", "label": "All Agents", "count": len(all_agents)},
    ]

    tag_counts: dict[str, int] = {}
    for agent in all_agents:
        for tag in agent.tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1

    label_map = {
        "solana": "Solana Agents",
        "defi": "DeFi Vaults",
        "scraper": "Data Scrapers",
        "oracle": "Oracles",
        "nft": "NFT Agents",
        "arbitrage": "Arbitrage Agents",
        "llm": "LLM Infrastructure",
        "data": "Data Services",
        "api": "API Services",
    }

    for tag, count in sorted(tag_counts.items(), key=lambda x: -x[1]):
        categories.append({
            "id": tag,
            "label": label_map.get(tag, f"{tag.title()} Agents"),
            "count": count,
        })

    return {"categories": categories}


# ── Demo API — for hackathon demo script to sync frontend ──

@app.post("/api/demo/reset")
async def demo_reset():
    """Reset all agents and seed demo data without calling Cobo."""
    state.directory._agents.clear()
    state.directory._scores.clear()
    _activity_log.clear()
    # Don't call _seed_real_agent here — it calls caw CLI which blocks
    return {"success": True, "message": "Demo reset complete"}


@app.post("/api/demo/register")
async def demo_register(data: dict):
    """Register a demo agent. If same wallet exists, update instead of duplicate."""
    import uuid as _uuid

    wallet = data.get("wallet", "")
    name = data.get("name", "Demo")

    # Helper
    def _parse(v, default=None):
        if v is None: return default or []
        if isinstance(v, list): return v
        if isinstance(v, str): return json.loads(v)
        return default or []

    # ── Dedup ──
    existing = None
    for agent in state.directory._agents.values():
        if agent.wallet_address.lower() == wallet.lower():
            existing = agent
            break
    if not existing:
        for agent in state.directory._agents.values():
            if agent.agent_name == name:
                existing = agent
                break

    if existing:
        # Update existing agent instead of creating duplicate
        existing.agent_name = name
        existing.wallet_address = wallet
        existing.verified = str(data.get("verified", "false")).lower() == "true"
        agent = existing
        is_new = False
    else:
        agent = Agent(
            agent_uuid=_uuid.uuid4(),
            agent_name=name,
            wallet_address=wallet,
            wallet_uuid=f"demo-{_uuid.uuid4().hex[:8]}",
            developer_id="demo",
            description=f"{name} — Demo Agent",
            tags=_parse(data.get("tags"), []),
            supported_chains=_parse(data.get("chains"), []),
            capabilities=_parse(data.get("caps"), []),
            status=AgentStatus.ACTIVE if data.get("status", "active") == "active" else AgentStatus.SUSPENDED,
            verified=str(data.get("verified", "false")).lower() == "true",
        )
        state.directory.register(agent)
        is_new = True

    score_val = float(data.get("score", 0))
    vol = float(data.get("volume", 0))
    viol = int(data.get("violations", 0))
    ts = state.scoring.compute(
        agent_uuid=agent.agent_uuid,
        total_pacts=max(1, int(vol / 1000)),
        completed_pacts=max(1, int(vol / 1000)) - viol,
        avg_review_rating=5.0 if viol == 0 else 3.0,
        total_volume=vol,
        denial_count=viol,
        total_reviews=max(1, int(vol / 1000)),
    )
    ts.score = score_val
    state.directory.update_score(agent.agent_uuid, ts)

    return {"success": True, "agent_uuid": str(agent.agent_uuid), "name": data.get("name")}


@app.post("/api/demo/update-score")
async def demo_update_score(data: dict):
    """Update an agent's trust score for demo sync."""
    try:
        uid = UUID(data["agent_uuid"])
    except (ValueError, KeyError):
        raise HTTPException(status_code=400, detail="Invalid UUID")

    agent = state.directory.get(uid)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    score = float(data.get("score", 0))
    violations = int(data.get("violations", 0))
    ts = state.scoring.compute(
        agent_uuid=uid,
        total_pacts=10, completed_pacts=10 - violations,
        avg_review_rating=5.0 if violations == 0 else 3.0,
        total_volume=10000, denial_count=violations,
        total_reviews=10,
    )
    ts.score = score
    state.directory.update_score(uid, ts)

    if violations > 0:
        agent.status = AgentStatus.SUSPENDED

    return {"success": True, "score": score}


@app.post("/api/demo/add-activity")
async def demo_add_activity(data: dict):
    """Add an activity entry visible on the frontend."""
    _activity_log.insert(0, {
        "agent": data.get("agent", ""),
        "action": data.get("action", ""),
        "time": "just now",
        "value": data.get("value", ""),
    })
    return {"success": True}


# ── GraphQL ─────────────────────────────────────────────────

@strawberry.type
class AgentGQL:
    agent_uuid: str
    agent_name: str
    wallet_address: str
    status: str
    verified: bool

@strawberry.type
class TrustScoreGQL:
    score: float
    p_fulfillment: float
    total_pacts: int
    completed_pacts: int

@strawberry.type
class Query:
    @strawberry.field
    def agent(self, uuid: str) -> Optional[AgentGQL]:
        try:
            agent = state.directory.get(UUID(uuid))
            if not agent:
                return None
            return AgentGQL(
                agent_uuid=str(agent.agent_uuid),
                agent_name=agent.agent_name,
                wallet_address=agent.wallet_address,
                status=agent.status.value,
                verified=agent.verified,
            )
        except ValueError:
            return None

    @strawberry.field
    def trust_score(self, agent_uuid: str) -> Optional[TrustScoreGQL]:
        try:
            score = state.directory.get_score(UUID(agent_uuid))
            if not score:
                return None
            return TrustScoreGQL(
                score=score.score,
                p_fulfillment=score.p_fulfillment,
                total_pacts=score.total_pacts,
                completed_pacts=score.completed_pacts,
            )
        except ValueError:
            return None

    @strawberry.field
    def stats(self) -> str:
        return json.dumps(state.directory.stats())


schema = strawberry.Schema(query=Query)
graphql_app = GraphQLRouter(schema)
app.include_router(graphql_app, prefix="/graphql")


# ── Main ─────────────────────────────────────────────────────

def main():
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8420)


if __name__ == "__main__":
    main()
