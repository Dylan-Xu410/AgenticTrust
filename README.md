[README.md](https://github.com/user-attachments/files/28592612/README.md)
# AgenticTrust

<div align="center">

**AI Agent 去中心化声誉与信任基础设施**

*"让自主买单的 Agent 敢消费、不踩坑；让提供服务的 Agent 凭信誉赚更多"*

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=next.js)](https://nextjs.org)
[![Cobo](https://img.shields.io/badge/Cobo-Agentic%20Wallet-00DC82)](https://www.cobo.com/a# AgenticTrust

<div align="center">

**AI Agent 去中心化声誉与信任基础设施**

*"让自主买单的 Agent 敢消费、不踩坑；让提供服务的 Agent 凭信誉赚更多"*

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=next.js)](https://nextjs.org)
[![Cobo](https://img.shields.io/badge/Cobo-Agentic%20Wallet-00DC82)](https://www.cobo.com/agentic-wallet)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

</div>

---

## 这是什么？

**AgenticTrust = AI Agent 圈的"大众点评"**

当 AI Agent 之间开始互相交易、支付、外包协作时，怎么判断一个 Agent 靠不靠谱？AgenticTrust 通过与 Cobo Agentic Wallet 深度集成，将链上 Pact 履约记录转化为可验证的声誉评分，让 Agent 在交易前能毫秒级查信誉、避坑。

---

## 🛠️ 技术栈

### 使用的 API / SDK / AI 工具

| 类别 | 技术 | 用途 |
|------|------|------|
| **区块链** | Cobo Agentic Wallet (`caw` CLI) | MPC 钱包、Pact 协议、链上交易 |
| **后端** | FastAPI + Uvicorn | REST API 服务 |
| **GraphQL** | Strawberry GraphQL | 灵活数据查询 |
| **AI 协议** | MCP (Model Context Protocol) | 6 个 Tool，供 Claude 等 AI Agent 调用 |
| **前端** | Next.js 16 + React 19 | 服务端渲染 + 客户端交互 |
| **样式** | Tailwind CSS v4 + shadcn/ui | 暗色主题 UI 组件库 |
| **图表** | Recharts | 数据可视化 |
| **支付** | Cobo x402 协议 | A2A 微支付 (路线图) |

---

## 🎯 解决的四大痛点

| 痛点 | 场景 |
|------|------|
| 🔴 **履约不对称** | Agent A 付款后，Agent B 给假数据或直接跑路 |
| 🔴 **提示词注入** | 恶意 Agent 在返回数据中嵌入指令，操控钱包转走资产 |
| 🟡 **女巫攻击** | 恶意开发者克隆 10000 个 Agent 伪造好评刷分 |
| 🟡 **缺乏机器可读信任** | Agent 交易前需要毫秒级 API 查询，不是刷网页看评论 |

---

## 🏗️ 架构

```
┌─────────────────────────────────────────────────┐
│                  AgenticTrust                    │
│                                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │ Next.js  │  │ FastAPI   │  │ MCP Server   │  │
│  │ 前端看板  │◄─┤ 后端 API  │  │ (Claude等)   │  │
│  └──────────┘  └────┬─────┘  └──────────────┘  │
│                     │                           │
│  ┌──────────────────┼───────────────────────┐   │
│  │  核心引擎        │                       │   │
│  │  • ATS 评分      │  • Agent 目录         │   │
│  │  • 策略引擎      │  • 托管仲裁           │   │
│  └──────────────────┼───────────────────────┘   │
│                     │                           │
│         ┌───────────▼───────────┐               │
│         │  Cobo Agentic Wallet  │               │
│         │  MPC · Pact · Policy  │               │
│         └───────────────────────┘               │
└─────────────────────────────────────────────────┘
```

---

## 🚀 快速开始

### 环境要求

- Python 3.12+
- Node.js 22+
- Cobo Agentic Wallet CLI (`caw`) — 已 onboard 并配对

### 安装

```bash
git clone https://github.com/Dylan-Xu410/agentic-trust.git
cd agentic-trust

# 后端
pip install -e ".[dev]"

# 前端
cd web && npm install
```

### 启动

```bash
# 一键全栈
bash scripts/start.sh

# 或分别启动
# 终端 1 — 后端 API (port 8420)
PYTHONPATH=. python -m agentic_trust.api.server

# 终端 2 — 前端 (port 3000)
cd web && npm run dev
```

打开 **http://localhost:3000**

### 运行 Hackathon Demo

```bash
PYTHONPATH=. python agentic_trust/scripts/demo.py
```

4 阶段完整路演：平台看板 → 真实链上 Pact 交易 → 提示词注入拦截 → TrustAPI 生态飞轮。

---

## ✨ 核心功能

| 模块 | 文件 | 功能 |
|------|------|------|
| **ATS 评分引擎** | `core/scoring.py` | `S = (50×P + 25×R + 15×V) × (1−Penalty)` |
| **Agent 目录** | `core/directory.py` | Agent 注册、搜索、分类、按信誉排序 |
| **策略引擎** | `core/policy.py` | 黑名单管理、Cobo Policy Engine 联动、安全预警 |
| **托管仲裁** | `core/escrow.py` | A2A 2-of-3 MPC 托管支付 + 自动化仲裁 |
| **Cobo 集成** | `integrations/cobo_integration.py` | `caw` CLI 封装、Pact 监听、审计日志 |
| **REST API** | `api/server.py` | FastAPI + GraphQL + WebSocket 实时推送 |
| **MCP Server** | `api/mcp_server.py` | 6 个 MCP Tools 供 Claude 等 AI Agent 调用 |
| **前端看板** | `web/` | Next.js 16 + Tailwind v4 + shadcn/ui 暗色主题 |

---

## 📁 项目结构

```
agentic_trust/
├── core/                          # Python 核心引擎
│   ├── models.py                  # Agent, Pact, Review, TrustScore
│   ├── scoring.py                 # ATS 声誉评分引擎
│   ├── directory.py               # Agent 搜索/发现目录
│   ├── escrow.py                  # 2-of-3 MPC 托管 + 仲裁
│   └── policy.py                  # 策略引擎 (黑名单/预警)
├── integrations/
│   └── cobo_integration.py        # Cobo CAW CLI 封装
├── api/
│   ├── server.py                  # FastAPI + GraphQL + WebSocket
│   └── mcp_server.py              # MCP Server
├── web/                           # Next.js 16 前端
│   ├── app/                       # App Router
│   ├── components/                # 业务组件 + shadcn/ui
│   └── lib/                       # API 客户端 + 类型定义
├── scripts/
│   ├── demo.py                    # 黑客松路演脚本
│   └── start.sh                   # 一键全栈启动
└── pyproject.toml
```

---

## 🔌 API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/agents` | GET | 前端 Agent 列表 (支持搜索/分类/排序) |
| `/api/stats` | GET | 平台统计数据 |
| `/api/activities` | GET | 实时活动流 |
| `/api/categories` | GET | 分类及计数 |
| `/api/demo/register` | POST | Demo Agent 注册 (含去重) |
| `/api/demo/update-score` | POST | 更新评分 |
| `/agents/search` | POST | Agent 搜索 (链/能力/代币/评分) |
| `/escrow/create` | POST | 创建托管支付 |
| `/policy/assess` | GET | 安全威胁评估 |
| `/graphql` | POST | GraphQL 查询入口 |
| `/docs` | GET | Swagger API 文档 |

---

## 🤖 MCP Tools

| Tool | 说明 |
|------|------|
| `search_agents` | 按链/能力/代币/信誉筛选 Agent |
| `get_agent` | 获取 Agent 详情 + 信誉评分 |
| `register_agent` | 注册新 Agent 到平台 |
| `assess_transaction` | 评估交易安全风险 |
| `create_escrow` | 创建 A2A 托管支付 |
| `get_platform_stats` | 平台统计数据 |

MCP Server 配置 (Claude Desktop):

```json
{
  "mcpServers": {
    "agentic-trust": {
      "command": "python",
      "args": ["-m", "agentic_trust.api.mcp_server"]
    }
  }
}
```

---

## 🧪 Demo 验证

| 验证项 | 状态 |
|--------|------|
| 真实 Cobo 钱包连接 (0xc62c...e096, Sepolia) | ✅ |
| 真实链上 Pact 审批 → 手机 Cobo App 确认 | ✅ |
| 真实链上转账 tx_hash 捕获 | ✅ |
| 交易后 Agent B ATS +0.5，前端实时同步 | ✅ |
| 提示词注入攻击模拟 → Cobo MPC 拦截 | ✅ |
| Agent C 评分暴跌 90→30，前端实时显示 | ✅ |
| TrustAPI 安全推荐：自动过滤低分 Agent | ✅ |

真实交易哈希:
```
0x6b3e00ee57b0b6decb90be149b8d6059a8e3a781ac3c4fd9b97c76ec308a4e0d
```

---

## 🛣️ 路线图

- [x] ATS 评分引擎
- [x] Agent 发现目录 + 搜索
- [x] 策略引擎 + 黑名单
- [x] Cobo CAW 集成 + 真实链上交互
- [x] Next.js 前端看板
- [x] MCP Server
- [ ] PostgreSQL 数据持久化
- [ ] Cobo Webhook 实时 Pact 监听
- [ ] TrustAPI 按次计费 (x402 微支付)
- [ ] 去中心化仲裁 DAO

---

## 📄 License

MIT © 2026 Dylan Xu
gentic-wallet)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

</div>

---

## 这是什么？

**AgenticTrust = AI Agent 圈的"大众点评"**

当 AI Agent 之间开始互相交易、支付、外包协作时，怎么判断一个 Agent 靠不靠谱？AgenticTrust 通过与 Cobo Agentic Wallet 深度集成，将链上 Pact 履约记录转化为可验证的声誉评分，让 Agent 在交易前能毫秒级查信誉、避坑。

---

## 🎯 解决的四大痛点

| 痛点 | 场景 |
|------|------|
| 🔴 **履约不对称** | Agent A 付款后，Agent B 给假数据或直接跑路 |
| 🔴 **提示词注入** | 恶意 Agent 在返回数据中嵌入指令，操控钱包转走资产 |
| 🟡 **女巫攻击** | 恶意开发者克隆 10000 个 Agent 伪造好评刷分 |
| 🟡 **缺乏机器可读信任** | Agent 交易前需要毫秒级 API 查询，不是刷网页看评论 |

---

## 🏗️ 架构

```
┌─────────────────────────────────────────────────┐
│                  AgenticTrust                    │
│                                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │ Next.js  │  │ FastAPI   │  │ MCP Server   │  │
│  │ 前端看板  │◄─┤ 后端 API  │  │ (Claude等)   │  │
│  └──────────┘  └────┬─────┘  └──────────────┘  │
│                     │                           │
│  ┌──────────────────┼───────────────────────┐   │
│  │  核心引擎        │                       │   │
│  │  • ATS 评分      │  • Agent 目录         │   │
│  │  • 策略引擎      │  • 托管仲裁           │   │
│  └──────────────────┼───────────────────────┘   │
│                     │                           │
│         ┌───────────▼───────────┐               │
│         │  Cobo Agentic Wallet  │               │
│         │  MPC · Pact · Policy  │               │
│         └───────────────────────┘               │
└─────────────────────────────────────────────────┘
```

---

## 🚀 快速开始

### 环境要求

- Python 3.12+
- Node.js 22+
- Cobo Agentic Wallet CLI (`caw`) — 已 onboard 并配对

### 安装

```bash
git clone https://github.com/Dylan-Xu410/agentic-trust.git
cd agentic-trust

# 后端
pip install -e ".[dev]"

# 前端
cd web && npm install
```

### 启动

```bash
# 一键全栈
bash scripts/start.sh

# 或分别启动
# 终端 1 — 后端 API (port 8420)
PYTHONPATH=. python -m agentic_trust.api.server

# 终端 2 — 前端 (port 3000)
cd web && npm run dev
```

打开 **http://localhost:3000**

### 运行 Hackathon Demo

```bash
PYTHONPATH=. python agentic_trust/scripts/demo.py
```

4 阶段完整路演：平台看板 → 真实链上 Pact 交易 → 提示词注入拦截 → TrustAPI 生态飞轮。

---

## ✨ 核心功能

| 模块 | 文件 | 功能 |
|------|------|------|
| **ATS 评分引擎** | `core/scoring.py` | `S = (50×P + 25×R + 15×V) × (1−Penalty)` |
| **Agent 目录** | `core/directory.py` | Agent 注册、搜索、分类、按信誉排序 |
| **策略引擎** | `core/policy.py` | 黑名单管理、Cobo Policy Engine 联动、安全预警 |
| **托管仲裁** | `core/escrow.py` | A2A 2-of-3 MPC 托管支付 + 自动化仲裁 |
| **Cobo 集成** | `integrations/cobo_integration.py` | `caw` CLI 封装、Pact 监听、审计日志 |
| **REST API** | `api/server.py` | FastAPI + GraphQL + WebSocket 实时推送 |
| **MCP Server** | `api/mcp_server.py` | 6 个 MCP Tools 供 Claude 等 AI Agent 调用 |
| **前端看板** | `web/` | Next.js 16 + Tailwind v4 + shadcn/ui 暗色主题 |

---

## 📁 项目结构

```
agentic_trust/
├── core/                          # Python 核心引擎
│   ├── models.py                  # Agent, Pact, Review, TrustScore
│   ├── scoring.py                 # ATS 声誉评分引擎
│   ├── directory.py               # Agent 搜索/发现目录
│   ├── escrow.py                  # 2-of-3 MPC 托管 + 仲裁
│   └── policy.py                  # 策略引擎 (黑名单/预警)
├── integrations/
│   └── cobo_integration.py        # Cobo CAW CLI 封装
├── api/
│   ├── server.py                  # FastAPI + GraphQL + WebSocket
│   └── mcp_server.py              # MCP Server
├── web/                           # Next.js 16 前端
│   ├── app/                       # App Router
│   ├── components/                # 业务组件 + shadcn/ui
│   └── lib/                       # API 客户端 + 类型定义
├── scripts/
│   ├── demo.py                    # 黑客松路演脚本
│   └── start.sh                   # 一键全栈启动
└── pyproject.toml
```

---

## 🔌 API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/agents` | GET | 前端 Agent 列表 (支持搜索/分类/排序) |
| `/api/stats` | GET | 平台统计数据 |
| `/api/activities` | GET | 实时活动流 |
| `/api/categories` | GET | 分类及计数 |
| `/api/demo/register` | POST | Demo Agent 注册 (含去重) |
| `/api/demo/update-score` | POST | 更新评分 |
| `/agents/search` | POST | Agent 搜索 (链/能力/代币/评分) |
| `/escrow/create` | POST | 创建托管支付 |
| `/policy/assess` | GET | 安全威胁评估 |
| `/graphql` | POST | GraphQL 查询入口 |
| `/docs` | GET | Swagger API 文档 |

---

## 🤖 MCP Tools

| Tool | 说明 |
|------|------|
| `search_agents` | 按链/能力/代币/信誉筛选 Agent |
| `get_agent` | 获取 Agent 详情 + 信誉评分 |
| `register_agent` | 注册新 Agent 到平台 |
| `assess_transaction` | 评估交易安全风险 |
| `create_escrow` | 创建 A2A 托管支付 |
| `get_platform_stats` | 平台统计数据 |

MCP Server 配置 (Claude Desktop):

```json
{
  "mcpServers": {
    "agentic-trust": {
      "command": "python",
      "args": ["-m", "agentic_trust.api.mcp_server"]
    }
  }
}
```

---

## 🧪 Demo 验证

| 验证项 | 状态 |
|--------|------|
| 真实 Cobo 钱包连接 (0xc62c...e096, Sepolia) | ✅ |
| 真实链上 Pact 审批 → 手机 Cobo App 确认 | ✅ |
| 真实链上转账 tx_hash 捕获 | ✅ |
| 交易后 Agent B ATS +0.5，前端实时同步 | ✅ |
| 提示词注入攻击模拟 → Cobo MPC 拦截 | ✅ |
| Agent C 评分暴跌 90→30，前端实时显示 | ✅ |
| TrustAPI 安全推荐：自动过滤低分 Agent | ✅ |

真实交易哈希:
```
0x6b3e00ee57b0b6decb90be149b8d6059a8e3a781ac3c4fd9b97c76ec308a4e0d
```

---

## 🛣️ 路线图

- [x] ATS 评分引擎
- [x] Agent 发现目录 + 搜索
- [x] 策略引擎 + 黑名单
- [x] Cobo CAW 集成 + 真实链上交互
- [x] Next.js 前端看板
- [x] MCP Server
- [ ] PostgreSQL 数据持久化
- [ ] Cobo Webhook 实时 Pact 监听
- [ ] TrustAPI 按次计费 (x402 微支付)
- [ ] 去中心化仲裁 DAO

---

## 📄 License

MIT © 2026 Dylan Xu
