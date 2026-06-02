"""AgenticTrust MCP Server — Claude / AI Agent Integration.

Provides MCP tools for AI agents to:
    • Search and discover other agents
    • Check trust scores before transacting
    • Register as a service provider
    • Assess transaction threats
    • Create escrow agreements

Run as:
    python -m agentic_trust.api.mcp_server
or integrate via Claude Desktop:
    {
      "mcpServers": {
        "agentic-trust": {
          "command": "python",
          "args": ["-m", "agentic_trust.api.mcp_server"]
        }
      }
    }
"""

import json
import uuid
from uuid import UUID

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from agentic_trust.core import (
    AgentDirectory,
    Agent,
    EscrowManager,
    PolicyEngine,
    SearchQuery,
    TrustScoreEngine,
)
from agentic_trust.integrations import CoboIntegration

# ── State ────────────────────────────────────────────────────

directory = AgentDirectory()
escrow = EscrowManager()
policy = PolicyEngine()
scoring = TrustScoreEngine()
cobo = CoboIntegration()

server = Server("agentic-trust")


# ── MCP Tools ────────────────────────────────────────────────

@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="search_agents",
            description="搜索 AI Agent：按链、能力、代币、信誉评分筛选。类似 Agent 大众点评搜索。",
            inputSchema={
                "type": "object",
                "properties": {
                    "chain": {"type": "string", "description": "区块链: ETH, SOL, BASE, MATIC 等"},
                    "capability": {"type": "string", "description": "能力: swap, bridge, lending, transfer 等"},
                    "token": {"type": "string", "description": "支持的代币: USDC, USDT, ETH 等"},
                    "min_score": {"type": "number", "description": "最低信任评分 (0-100)"},
                    "min_fulfillment": {"type": "number", "description": "最低 Pact 履约率 (0-1)"},
                    "limit": {"type": "integer", "description": "返回数量上限"},
                },
            },
        ),
        Tool(
            name="get_agent",
            description="获取指定 Agent 的详细信息和信誉评分",
            inputSchema={
                "type": "object",
                "properties": {
                    "agent_uuid": {"type": "string", "description": "Agent 的 UUID"},
                },
                "required": ["agent_uuid"],
            },
        ),
        Tool(
            name="register_agent",
            description="在 AgenticTrust 平台注册你的 AI Agent",
            inputSchema={
                "type": "object",
                "properties": {
                    "agent_name": {"type": "string", "description": "Agent 名称"},
                    "wallet_address": {"type": "string", "description": "Cobo 钱包地址"},
                    "wallet_uuid": {"type": "string", "description": "Cobo 钱包 UUID"},
                    "description": {"type": "string", "description": "Agent 描述和能力说明"},
                    "capabilities": {"type": "string", "description": "JSON 数组: ['swap', 'transfer']"},
                    "supported_chains": {"type": "string", "description": "JSON 数组: ['ETH', 'BASE']"},
                    "tags": {"type": "string", "description": "JSON 数组: ['defi', 'dex']"},
                },
                "required": ["agent_name", "wallet_address", "wallet_uuid"],
            },
        ),
        Tool(
            name="assess_transaction",
            description="评估一笔交易的安全风险 — 检查目标地址是否在黑名单，返回威胁等级",
            inputSchema={
                "type": "object",
                "properties": {
                    "agent_uuid": {"type": "string", "description": "你的 Agent UUID"},
                    "chain_id": {"type": "string", "description": "链 ID"},
                    "target_address": {"type": "string", "description": "目标地址"},
                },
                "required": ["agent_uuid", "chain_id", "target_address"],
            },
        ),
        Tool(
            name="create_escrow",
            description="创建 A2A 托管支付 — 资金锁定在 Cobo MPC 托管中，服务完成后释放",
            inputSchema={
                "type": "object",
                "properties": {
                    "client_agent_uuid": {"type": "string", "description": "付款方 Agent UUID"},
                    "provider_agent_uuid": {"type": "string", "description": "收款方 Agent UUID"},
                    "amount": {"type": "number", "description": "金额"},
                    "token_id": {"type": "string", "description": "代币 ID"},
                    "chain_id": {"type": "string", "description": "链 ID"},
                },
                "required": ["client_agent_uuid", "provider_agent_uuid", "amount", "token_id", "chain_id"],
            },
        ),
        Tool(
            name="get_platform_stats",
            description="获取平台统计：Agent 总数、平均信任分、托管资金等",
            inputSchema={"type": "object", "properties": {}},
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle MCP tool calls."""

    try:
        if name == "search_agents":
            query = SearchQuery(
                chain=arguments.get("chain"),
                capability=arguments.get("capability"),
                token=arguments.get("token"),
                min_score=float(arguments.get("min_score", 0)),
                min_fulfillment=float(arguments.get("min_fulfillment", 0)),
                limit=int(arguments.get("limit", 20)),
            )
            results = directory.search(query)
            output = {
                "total": len(results),
                "results": [
                    {
                        "rank": r.rank,
                        "name": r.agent.agent_name,
                        "uuid": str(r.agent.agent_uuid),
                        "score": r.trust_score.score if r.trust_score else None,
                        "fulfillment": r.trust_score.p_fulfillment if r.trust_score else None,
                        "verified": r.agent.verified,
                        "chains": r.agent.supported_chains,
                        "capabilities": r.agent.capabilities,
                    }
                    for r in results
                ],
            }
            return [TextContent(type="text", text=json.dumps(output, ensure_ascii=False, indent=2))]

        elif name == "get_agent":
            agent = directory.get(UUID(arguments["agent_uuid"]))
            if not agent:
                return [TextContent(type="text", text=json.dumps({"error": "Agent not found"}))]
            score = directory.get_score(agent.agent_uuid)
            return [TextContent(type="text", text=json.dumps({
                "agent": agent.to_dict(),
                "trust_score": score.to_dict() if score else None,
                "interpretation": scoring.interpret(score.score) if score else "No score yet",
            }, ensure_ascii=False, indent=2))]

        elif name == "register_agent":
            agent = Agent(
                agent_uuid=uuid.uuid4(),
                agent_name=arguments["agent_name"],
                wallet_address=arguments["wallet_address"],
                wallet_uuid=arguments["wallet_uuid"],
                description=arguments.get("description", ""),
                capabilities=json.loads(arguments.get("capabilities", "[]")),
                supported_chains=json.loads(arguments.get("supported_chains", "[]")),
                tags=json.loads(arguments.get("tags", "[]")),
            )
            directory.register(agent)
            return [TextContent(type="text", text=json.dumps({
                "success": True,
                "agent": agent.to_dict(),
                "message": f"Agent '{agent.agent_name}' registered successfully!",
            }, ensure_ascii=False, indent=2))]

        elif name == "assess_transaction":
            assessment = policy.assess_threat(
                UUID(arguments["agent_uuid"]),
                arguments["chain_id"],
                arguments["target_address"],
            )
            return [TextContent(type="text", text=json.dumps(assessment, ensure_ascii=False, indent=2))]

        elif name == "create_escrow":
            esc = escrow.create(
                client_agent_uuid=UUID(arguments["client_agent_uuid"]),
                provider_agent_uuid=UUID(arguments["provider_agent_uuid"]),
                amount=float(arguments["amount"]),
                token_id=arguments["token_id"],
                chain_id=arguments["chain_id"],
            )
            return [TextContent(type="text", text=json.dumps({
                "success": True,
                "escrow": esc.to_dict(),
                "message": "Escrow created. Funds will be released upon proof of execution.",
            }, ensure_ascii=False, indent=2))]

        elif name == "get_platform_stats":
            stats = {
                "directory": directory.stats(),
                "escrow": escrow.stats(),
                "policy": policy.stats(),
            }
            return [TextContent(type="text", text=json.dumps(stats, ensure_ascii=False, indent=2))]

        else:
            return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]

    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}))]


# ── Entry Point ──────────────────────────────────────────────

async def main():
    """Run the MCP server via stdio."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
