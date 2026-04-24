# PID Agent - AI Agent 工作流系统

> 基于 GenericAgent 的 AI 原生任务自动化工作流平台，让 AI Agent 在隔离沙箱中自动化完成开发任务。

## 项目简介

PID Agent 是一个 **AI Agent 工作流管理系统**，通过主流程 Prompt 驱动 Agent 执行链路，在沙箱环境中安全地执行代码、读写文件、调用工具，实现「需求 → 任务 → 执行 → 结果」的完整闭环。

![PID Agent 演示](./doc/show.png)

### 核心能力

| 能力 | 说明 |
|------|------|
| **任务管理** | 创建和管理待执行的任务（标题 + 描述） |
| **主流程 Agent** | 通过自然语言 Prompt 定义执行链路，可复用、可扩展 |
| **模型配置** | 支持任意 OpenAI 兼容 API（GPT-4、Claude、DeepSeek 等） |
| **执行看板** | 创建执行任务，实时查看输出日志，支持重跑和对话追问 |
| **SSE 实时流** | Server-Sent Events 推送执行过程到前端，毫秒级展示 |
| **对话交互** | 执行完成后可继续与 Agent 对话，带完整历史上下文 |
| **沙箱集成** | 可选 Git 仓库作为工作目录，自动追踪代码变更 |

## 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| 前端 | **Next.js 16 + React 19 + Ant Design 5** | SSR/CSR 混合渲染，企业级 UI 组件库 |
| 后端 | **FastAPI + Python 3.11+** | 高性能异步 Web 框架，自动生成 OpenAPI 文档 |
| 数据库 | **PostgreSQL / SQLite (psycopg)** | SQLAlchemy ORM，Alembic 数据库迁移 |
| AI 引擎 | **GenericAgent Core** | Agent Loop 多轮循环：LLM 思考 → 工具调用 → 结果反馈 |
| 实时通信 | **Server-Sent Events (SSE)** | 轻量实时推送，无需 WebSocket |

## 系统架构

```
┌─────────────────────────────────────────────────────┐
│                  浏览器 / Next.js 前端                 │
│            Ant Design UI + SSE EventSource           │
└──────────────────────┬──────────────────────────────┘
                       │ HTTP API / SSE Stream
┌──────────────────────▼──────────────────────────────┐
│              FastAPI 后端 (Python)                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────────┐ │
│  │ CRUD API │ │ SSE 流   │ │ Execution Service     │ │
│  │ 模型/任务 │ │ 实时推送  │ │ AgentExecutor        │ │
│  │/Agent/执行│ │         │ │ ├─ PidAgentHandler    │ │
│  └──────────┘ └──────────┘ │ ├─ agent_runner_loop  │ │
│                           │ └─ output buffer       │ │
│  ┌──────────┐ ┌──────────┐ └──────────────────────┘ │
│  │SQLAlchemy│ │ Chat     │                          │
│  │ ORM      │ │ Service  │                          │
│  └────┬─────┘ └──────────┘                          │
└───────┼─────────────────────────────────────────────┘
        │
┌───────▼─────────────────────────────────────────────┐
│              PostgreSQL / SQLite                      │
│   tasks │ main_agents │ models │ executions │ outputs │
└─────────────────────────────────────────────────────┘

                        │ LLM API Call
┌──────────────────────▼──────────────────────────────┐
│              OpenAI 兼容 API                         │
│         GPT-4 / Claude / DeepSeek / ...              │
└─────────────────────────────────────────────────────┘
```

## 项目结构

```
pid-agent/
├── backend/                     # Python 后端 (FastAPI)
│   ├── app/
│   │   ├── main.py             # 应用入口，uvicorn 启动
│   │   ├── config.py            # Pydantic Settings 配置
│   │   ├── database.py          # SQLAlchemy 引擎 & Session
│   │   ├── models.py            # ORM 数据模型
│   │   ├── schemas.py           # Pydantic 请求/响应 Schema
│   │   ├── api/                 # REST API 路由层
│   │   │   ├── executions.py    # 执行 CRUD + SSE 流 + 对话
│   │   │   ├── tasks.py         # 任务管理
│   │   │   ├── main_agents.py   # 主流程 Agent 管理
│   │   │   ├── models.py        # 模型配置管理
│   │   │   ├── skills.py        # Skill 管理
│   │   │   └── sandboxes.py     # 沙箱管理
│   │   ├── services/
│   │   │   └── execution_service.py  # 执行引擎 + SSE + Chat
│   │   ├── integrations/
│   │   │   ├── agent_executor.py # Agent 执行器核心逻辑
│   │   │   └── generic_agent_core/  # GenericAgent 核心模块
│   │   └── tests/
│   ├── alembic/                 # 数据库迁移
│   ├── requirements.txt         # Python 依赖
│   └── venv/                    # 虚拟环境
│
├── frontend/                    # Next.js 前端
│   ├── app/
│   │   ├── dashboard/page.tsx   # 执行看板（主页）
│   │   ├── layout.tsx           # 根布局
│   │   └── globals.css          # 全局样式
│   ├── lib/
│   │   ├── types.ts             # TypeScript 类型定义
│   │   └── api.ts               # Axios API 封装
│   ├── components/              # 公共组件
│   ├── package.json
│   └── pnpm-lock.yaml
│
├── requirements.md              # 需求文档
├── technical-design.md          # 技术设计文档
└── README.md                    # 本文件
```

## 快速开始

### 前置条件

- **Python 3.11+**
- **Node.js 18+** (推荐使用 [pnpm](https://pnpm.io/installation))
- **PostgreSQL** (或修改 `DATABASE_URL` 使用 SQLite)

### 1. 克隆项目

```bash
git clone <repo-url>
cd pid-agent
```

### 2. 启动后端

```bash
cd backend

# 创建虚拟环境（首次）
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置数据库（可选：创建 .env 文件覆盖默认配置）
# 默认连接: postgresql+psycopg://postgres:postgres@localhost:5432/pid_agent
cat > .env << 'EOF'
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/pid_agent
EOF

# 启动后端服务（端口 8000）
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

后端启动后访问：
- API 文档: http://localhost:8000/docs (Swagger UI)
- 健康检查: http://localhost:8000/health

### 3. 启动前端

```bash
cd frontend

# 安装依赖
pnpm install

# 启动开发服务器（端口 3000）
pnpm dev
```

前端启动后访问: **http://localhost:3000**

### 4. 开始使用

1. **配置模型**: 进入「设置」页面，添加 OpenAI 兼容的模型（Base URL + Model Name + API Key）
2. **创建主流程 Agent**: 定义执行 Prompt，描述 Agent 应该如何完成任务
3. **创建任务**: 填写任务标题和描述
4. **创建执行**: 选择任务 + 主流程 Agent + 模型，点击「创建并启动」
5. **查看结果**: 在执行看板中实时查看日志，或打开「对话」进行追问

## 核心功能说明

### 执行引擎

执行引擎是系统的核心，基于 GenericAgent 的 `agent_runner_loop` 实现：

1. **LLM 思考**: Agent 根据系统 Prompt 和用户任务生成决策
2. **工具调用**: Agent 选择并调用工具（code_run、file_read、file_write 等）
3. **结果反馈**: 工具执行结果返回给 LLM 进行下一步思考
4. **多轮循环**: 重复上述步骤直到任务完成或达到最大轮次

### 输出缓冲机制

为了避免每个 token 都产生一条 SSE 消息导致前端显示混乱（"每词一行"问题），实现了智能输出缓冲：

- **时间窗口**: 200ms 内的小片段合并为一条消息
- **大小阈值**: 缓冲区超过 30 字符立即刷新
- **类型区分**: `output` 类型走缓冲，`log`/`error`/`result` 类型即时发送
- **历史批处理**: 首次连接时一次性发送全部历史记录（`history_batch`），避免重复

### 对话功能

执行完成后可通过「对话」按钮继续与 Agent 交流：

- 自动加载原始任务内容和执行结果作为上下文
- 支持最多 20 条历史消息传递给 LLM
- SSE 流式输出助手回复
- 对话记录持久化到数据库

## API 概览

基础路径: `/api/v1`

| 模块 | 方法 | 路径 | 说明 |
|------|------|------|------|
| 模型 | GET/POST | `/models` | 模型列表 / 新增 |
| 主流程 | GET/POST/PUT/DELETE | `/main-agents` | Agent CRUD |
| 任务 | GET/POST/PUT/DELETE | `/tasks` | 任务 CRUD |
| 沙箱 | GET/POST/PUT/DELETE | `/sandboxes` | 沙箱 CRUD |
| Skill | GET/POST/DELETE | `/skills` | Skill 管理 |
| 执行 | GET/POST | `/executions` | 执行列表 / 创建 |
| 执行 | POST | `/executions/{id}/run` | 启动执行 |
| 执行 | POST | `/executions/{id}/rerun` | 重跑 |
| 执行 | GET | `/executions/{id}/outputs` | 获取输出明细 |
| 执行 | GET | `/executions/{id}/stream` | **SSE 实时流** |
| 对话 | POST | `/executions/{id}/chat` | 同步对话 |
| 对话 | POST | `/executions/{id}/chat/send` | 发送消息(SSE) |
| 对话 | GET | `/executions/{id}/chat/stream` | 对话 SSE 流 |

## 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres@localhost:5432/pid_agent` | 数据库连接串 |
| `DEBUG` | `True` | 调试模式 |
| `BACKEND_CORS_ORIGINS` | `["http://localhost:3000"]` | CORS 允许的来源 |

可在项目根目录或 `backend/` 目录下创建 `.env` 文件进行配置。

## 欢迎点赞

有问题可以微信关注我的公众号给我留言！ 欢迎star和fork！

![微信扫码](./doc/weixin.JPG)

---
春天来了，夏天还会远吗~
