# Multica Agent 工作流系统 - 技术方案文档

> 版本：v1.0  
> 日期：2025-04-23

---

## 一、技术选型

### 1.1 整体架构

```
┌──────────────────────────────────────────────────────────┐
│                    桌面客户端 (Tauri)                      │
│                  ┌──────────────────┐                     │
│                  │   Next.js 前端    │                     │
│                  │   (Ant Design)   │                     │
│                  └────────┬─────────┘                     │
│                           │ HTTP API                      │
│                  ┌────────┴─────────┐                     │
│                  │    Go 后端 API     │                     │
│                  │     (Gin)        │                     │
│                  └────────┬─────────┘                     │
│                           │                               │
│            ┌──────────────┼──────────────┐                │
│            ↓              ↓              ↓                │
│   ┌─────────────┐ ┌─────────────┐ ┌─────────────┐       │
│   │ PostgreSQL  │ │Cube Sandbox │ │  LLM API    │       │
│   │    17       │ │  (E2B协议)   │ │(OpenAI兼容) │       │
│   └─────────────┘ └─────────────┘ └─────────────┘       │
└──────────────────────────────────────────────────────────┘
```

### 1.2 技术栈详情

| 层级 | 技术 | 版本 | 选型理由 |
|------|------|------|----------|
| 前端框架 | Next.js | 14+ | SSR + CSR、文件路由、生态完善 |
| UI 组件库 | Ant Design | 5.x | 企业级后台组件丰富，开箱即用 |
| 后端框架 | Go + Gin | 1.21+ | 高性能、编译型、并发友好 |
| ORM | GORM | 1.25+ | Go 生态主流 ORM，自动迁移 |
| 数据库 | PostgreSQL | 17 | JSONB 支持、稳定性强 |
| 沙箱 | Cube Sandbox | - | 真内核隔离、E2B 兼容、60ms 冷启动 |
| 桌面打包 | Tauri | 1.5+ | 轻量（<10MB）、Rust 安全、跨平台 |
| 包管理 | pnpm | - | 快速、节省磁盘空间 |

---

## 二、系统架构

### 2.1 分层架构

```
┌─────────────────────────────────────────┐
│            Presentation Layer           │
│  Next.js Pages + Ant Design Components  │
├─────────────────────────────────────────┤
│              API Layer                  │
│        Go Gin REST API (CRUD)           │
├─────────────────────────────────────────┤
│           Service Layer                 │
│  Workflow Engine + Sandbox Manager +    │
│        LLM Client + Skill Loader       │
├─────────────────────────────────────────┤
│           Data Layer                    │
│     PostgreSQL + File System (Skills)   │
├─────────────────────────────────────────┤
│         Infrastructure Layer            │
│   Cube Sandbox + LLM API + Tauri       │
└─────────────────────────────────────────┘
```

### 2.2 核心模块

| 模块 | 职责 |
|------|------|
| **Workflow Engine** | 解析主流程 Prompt，驱动 Agent Loop 执行 |
| **Sandbox Manager** | 管理 Cube Sandbox 生命周期（创建/执行/恢复/销毁） |
| **LLM Client** | 封装 OpenAI 兼容 API 调用，支持多模型切换 |
| **Skill Loader** | 动态加载 skill/ 目录下的 Skill 模块 |
| **Execution Recorder** | 记录执行过程、保存变更文件、支持回放 |

---

## 三、数据库设计

### 3.1 ER 图

```
┌──────────┐     ┌──────────────┐     ┌──────────────┐
│  models  │     │ main_agents  │     │    skills    │
├──────────┤     ├──────────────┤     ├──────────────┤
│ id (PK)  │     │ id (PK)      │     │ id (PK)      │
│ name     │     │ name         │     │ name         │
│ base_url │     │ prompt       │     │ description  │
│model_name│     │ created_at   │     │ path         │
│ api_key  │     │ updated_at   │     │ installed_at │
└──────────┘     └──────────────┘     └──────────────┘
      │                 │                    
      │                 │                    
      ↓                 ↓                    
┌──────────────────────────────────────────────┐
│                 executions                    │
├──────────────────────────────────────────────┤
│ id (PK)                                      │
│ task_id (FK → tasks.id)                      │
│ sandbox_id (FK → sandboxes.id)               │
│ main_agent_id (FK → main_agents.id)          │
│ main_model_id (FK → models.id)               │
│ skill_model_overrides (JSONB)                │
│ run_count                                    │
│ current_run                                  │
│ status                                       │
│ output                                       │
│ changed_files (JSONB)                        │
│ executed_at                                  │
│ completed_at                                 │
└───────────────────┬──────────────────────────┘
                    │
                    ↓
┌──────────────────────────────────────────────┐
│             execution_outputs                 │
├──────────────────────────────────────────────┤
│ id (PK)                                      │
│ execution_id (FK → executions.id)            │
│ run_index                                    │
│ timestamp                                    │
│ content                                      │
└──────────────────────────────────────────────┘

┌──────────────┐     ┌──────────────┐
│    tasks     │     │  sandboxes   │
├──────────────┤     ├──────────────┤
│ id (PK)      │     │ id (PK)      │
│ title        │     │ name         │
│ description  │     │ env_prompt   │
│ status       │     │ preloaded_   │
│ created_at   │     │   projects   │
│ updated_at   │     │   (JSONB)    │
└──────────────┘     │ status       │
                     │ cube_sandbox │
                     │   _id        │
                     │ created_at   │
                     │ updated_at   │
                     └──────────────┘
```

### 3.2 表结构详情

#### models（模型配置）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| name | VARCHAR(255) | NOT NULL | 显示名称 |
| base_url | VARCHAR(512) | NOT NULL | API 基础地址 |
| model_name | VARCHAR(255) | NOT NULL | 模型 ID |
| api_key | VARCHAR(512) | NOT NULL | API 密钥 |
| created_at | TIMESTAMPTZ | DEFAULT now() | 创建时间 |
| updated_at | TIMESTAMPTZ | DEFAULT now() | 更新时间 |

#### main_agents（主流程 Agent）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| name | VARCHAR(255) | NOT NULL | Agent 名称 |
| prompt | TEXT | NOT NULL | 执行流程 Prompt |
| created_at | TIMESTAMPTZ | DEFAULT now() | 创建时间 |
| updated_at | TIMESTAMPTZ | DEFAULT now() | 更新时间 |

#### skills（Skill 管理）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| name | VARCHAR(255) | NOT NULL | Skill 名称 |
| description | TEXT | | 功能描述 |
| path | VARCHAR(512) | NOT NULL | 文件路径 |
| installed_at | TIMESTAMPTZ | DEFAULT now() | 安装时间 |

#### sandboxes（沙箱）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| name | VARCHAR(255) | NOT NULL | 沙箱名称 |
| env_prompt | TEXT | | 环境前置 Prompt |
| preloaded_projects | JSONB | DEFAULT '[]' | 预装项目 `[{name, repo_url, branch}]` |
| status | VARCHAR(50) | DEFAULT 'idle' | idle / running / completed |
| cube_sandbox_id | VARCHAR(255) | | Cube Sandbox 实例 ID |
| created_at | TIMESTAMPTZ | DEFAULT now() | 创建时间 |
| updated_at | TIMESTAMPTZ | DEFAULT now() | 更新时间 |

#### tasks（任务）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| title | VARCHAR(255) | NOT NULL | 任务标题 |
| description | TEXT | | 详细描述 |
| status | VARCHAR(50) | DEFAULT 'ready' | ready / running / completed / failed |
| created_at | TIMESTAMPTZ | DEFAULT now() | 创建时间 |
| updated_at | TIMESTAMPTZ | DEFAULT now() | 更新时间 |

#### executions（执行记录）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| task_id | UUID | FK → tasks.id | 关联任务 |
| sandbox_id | UUID | FK → sandboxes.id | 关联沙箱 |
| main_agent_id | UUID | FK → main_agents.id | 关联主流程 |
| main_model_id | UUID | FK → models.id | 主流程模型 |
| skill_model_overrides | JSONB | DEFAULT '{}' | Skill 模型覆盖 `{skill_name: model_id}` |
| run_count | INTEGER | DEFAULT 1 | 执行次数 |
| current_run | INTEGER | DEFAULT 0 | 当前轮次 |
| status | VARCHAR(50) | DEFAULT 'pending' | pending / running / completed / failed |
| output | TEXT | | 执行输出 |
| changed_files | JSONB | DEFAULT '[]' | 变更文件列表 |
| executed_at | TIMESTAMPTZ | DEFAULT now() | 执行时间 |
| completed_at | TIMESTAMPTZ | | 完成时间 |

#### execution_outputs（执行输出明细）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PK | 主键 |
| execution_id | UUID | FK → executions.id | 关联执行 |
| run_index | INTEGER | NOT NULL | 执行轮次 |
| timestamp | TIMESTAMPTZ | DEFAULT now() | 输出时间 |
| content | TEXT | NOT NULL | 输出内容 |

---

## 四、API 设计

### 4.1 接口总览

基础路径：`/api/v1`

| 模块 | 方法 | 路径 | 说明 |
|------|------|------|------|
| **模型** | GET | /models | 获取模型列表 |
| | POST | /models | 创建模型 |
| | PUT | /models/:id | 更新模型 |
| | DELETE | /models/:id | 删除模型 |
| **主流程** | GET | /main-agents | 获取 Agent 列表 |
| | POST | /main-agents | 创建 Agent |
| | PUT | /main-agents/:id | 更新 Agent |
| | DELETE | /main-agents/:id | 删除 Agent |
| **Skill** | GET | /skills | 获取 Skill 列表 |
| | POST | /skills | 安装 Skill |
| | DELETE | /skills/:id | 卸载 Skill |
| **沙箱** | GET | /sandboxes | 获取沙箱列表 |
| | POST | /sandboxes | 创建沙箱 |
| | PUT | /sandboxes/:id | 更新沙箱 |
| | DELETE | /sandboxes/:id | 删除沙箱 |
| **任务** | GET | /tasks | 获取任务列表 |
| | POST | /tasks | 创建任务 |
| | PUT | /tasks/:id | 更新任务 |
| | DELETE | /tasks/:id | 删除任务 |
| **执行** | GET | /executions | 获取执行列表 |
| | GET | /executions/:id | 获取执行详情 |
| | POST | /executions | 创建执行 |
| | GET | /executions/:id/outputs | 获取执行输出 |
| | POST | /executions/:id/rerun | 重新执行 |
| | GET | /executions/:id/stream | SSE 实时输出流 |

### 4.2 核心接口详细设计

#### 创建执行

```
POST /api/v1/executions

Request:
{
  "task_id": "uuid",
  "sandbox_id": "uuid",
  "main_agent_id": "uuid",
  "main_model_id": "uuid",
  "skill_model_overrides": {
    "code-review": "uuid-of-model-1",
    "test-gen": "uuid-of-model-2"
  },
  "run_count": 1
}

Response (201):
{
  "id": "uuid",
  "task_id": "uuid",
  "sandbox_id": "uuid",
  "main_agent_id": "uuid",
  "main_model_id": "uuid",
  "skill_model_overrides": "{}",
  "run_count": 1,
  "current_run": 0,
  "status": "pending",
  "output": "",
  "changed_files": "[]",
  "executed_at": "2025-04-23T10:00:00Z"
}
```

#### SSE 实时输出

```
GET /api/v1/executions/:id/stream

Response (SSE):
data: {"type": "output", "content": "Starting execution...", "timestamp": "..."}

data: {"type": "output", "content": "Running skill: code-review", "timestamp": "..."}

data: {"type": "output", "content": "Execution completed", "timestamp": "..."}

data: {"type": "done", "status": "completed"}
```

---

## 五、核心流程设计

### 5.1 执行工作流

```
                    ┌──────────┐
                    │ 用户创建  │
                    │  执行任务 │
                    └────┬─────┘
                         │
                    ┌────▼─────┐
                    │ 校验参数  │
                    │ 任务ready?│
                    │ 沙箱idle? │
                    └────┬─────┘
                         │
              ┌──────────┼──────────┐
              │ 校验通过  │          │ 校验失败
              ↓          │          ↓
    ┌──────────────┐     │    ┌──────────┐
    │ 更新任务状态  │     │    │ 返回错误  │
    │ → running    │     │    └──────────┘
    └──────┬───────┘     │
           │             │
    ┌──────▼───────┐     │
    │ 更新沙箱状态  │     │
    │ → running    │     │
    └──────┬───────┘     │
           │             │
    ┌──────▼───────────────────────────────┐
    │           执行循环 (run_count 次)     │
    │  ┌─────────────────────────────────┐ │
    │  │ 1. 加载沙箱环境 Prompt           │ │
    │  │ 2. 加载主流程 Agent Prompt       │ │
    │  │ 3. 组装 System Prompt:          │ │
    │  │    env_prompt + main_agent_prompt│ │
    │  │ 4. 组装 User Prompt:            │ │
    │  │    task.description             │ │
    │  │ 5. 调用 LLM (main_model)        │ │
    │  │ 6. 解析 LLM 输出中的 Skill 调用 │ │
    │  │ 7. 按 Skill 模型配置调用各 Skill │ │
    │  │ 8. 记录输出到 execution_outputs  │ │
    │  │ 9. 收集变更文件                  │ │
    │  └─────────────────────────────────┘ │
    └──────────────┬───────────────────────┘
                   │
           ┌───────▼────────┐
           │  收集执行结果    │
           │  保存变更文件    │
           └───────┬────────┘
                   │
           ┌───────▼────────┐
           │ 恢复沙箱初始状态 │
           └───────┬────────┘
                   │
           ┌───────▼────────┐
           │ 更新任务状态     │
           │ → completed     │
           └───────┬────────┘
                   │
           ┌───────▼────────┐
           │ 更新沙箱状态     │
           │ → idle          │
           └────────────────┘
```

### 5.2 Skill 调用机制

```
主流程 Prompt 输出
        │
        ↓
  解析 Skill 调用标记
  [SKILL:code-review] → 识别 Skill 名称
        │
        ↓
  查找 Skill 配置
  ├─ 检查 skill_model_overrides 中是否有该 Skill 的模型配置
  │   ├─ 有 → 使用覆盖的模型
  │   └─ 无 → 使用主流程默认模型
  │
  ↓
  加载 Skill 模块 (skill/ 目录)
        │
        ↓
  执行 Skill Prompt + LLM 调用
        │
        ↓
  返回 Skill 执行结果
```

### 5.3 沙箱生命周期管理

```
┌─────────┐     ┌──────────┐     ┌──────────┐
│  创建    │────→│  空闲     │────→│  执行中   │
│ (配置)   │     │  (idle)  │     │ (running)│
└─────────┘     └────┬─────┘     └────┬─────┘
                     │                │
                     │ ←──────────────┘
                     │   执行完成 + 恢复初始状态
                     │
                     ↓
                ┌─────────┐
                │  空闲     │ ← 可接受新任务
                │  (idle)  │
                └─────────┘
```

**恢复机制**：
- 执行前：Cube Sandbox 创建快照
- 执行后：基于快照回滚到初始状态
- Cube Sandbox 即将原生支持事件级快照回滚

---

## 六、前端设计

### 6.1 页面结构

```
┌────────────────────────────────────────────────────────┐
│  Multica Workflow                               ─ □ ✕ │
├──────────┬─────────────────────────────────────────────┤
│          │  执行看板                                    │
│ 执行看板  │ ┌──────────────────────────────────────┐   │
│ 任务管理  │ │  新建执行                              │   │
│ 沙箱管理  │ ├──────────────────────────────────────┤   │
│ 主流程   │ │  ID │任务│沙箱│主流程│状态│操作         │   │
│ Skill   │ │  1  │ .. │ .. │ .. │完成│查看 重跑     │   │
│ 设置     │ │  2  │ .. │ .. │ .. │运行│查看         │   │
│          │ └──────────────────────────────────────┘   │
│          │                                             │
│          │  [新建执行 Modal]                            │
│          │  ├ 选择任务 (ready)                          │
│          │  ├ 选择沙箱 (idle)                           │
│          │  ├ 选择主流程                                │
│          │  ├ 配置主流程模型                             │
│          │  ├ 配置 Skill 模型 (可选覆盖)                 │
│          │  ├ 执行次数                                  │
│          │  └ [开始执行]                                │
└──────────┴─────────────────────────────────────────────┘
```

### 6.2 页面清单

| 页面 | 路由 | 核心功能 |
|------|------|----------|
| 执行看板 | /dashboard | 执行列表、新建执行、实时查看、回放、重跑 |
| 任务管理 | /tasks | 任务 CRUD、状态筛选 |
| 沙箱管理 | /sandboxes | 沙箱 CRUD、控制台、预装项目 |
| 主流程 Agent | /main-agents | Agent CRUD、Prompt 编辑 |
| Skill 管理 | /skills | Skill 安装/卸载 |
| 设置 | /settings | 模型配置管理 |

### 6.3 关键交互

#### 新建执行流程
1. 点击「新建执行」→ 弹出配置 Modal
2. 依次选择：任务 → 沙箱 → 主流程 → 模型 → 执行次数
3. 可展开「Skill 模型覆盖」区域，为每个 Skill 单独指定模型
4. 点击「开始执行」→ 提交执行请求
5. 自动跳转到执行详情，实时显示输出

#### 执行回放
1. 点击已完成执行的「查看」按钮
2. 展示完整执行输出（支持滚动浏览）
3. 展示变更文件列表（可点击查看文件内容）
4. 支持按轮次筛选输出

---

## 七、Cube Sandbox 集成方案

### 7.1 架构

```
┌─────────────┐     E2B SDK      ┌──────────────┐     KVM      ┌──────────┐
│  Go 后端     │ ──────────────→  │ CubeAPI      │ ──────────→ │ MicroVM  │
│ (Sandbox    │    HTTP API      │ (REST 网关)   │             │ (沙箱实例)│
│  Manager)   │                  │ :3000        │             │          │
└─────────────┘                  └──────────────┘             └──────────┘
```

### 7.2 集成方式

- 通过 E2B 兼容的 REST API 与 Cube Sandbox 交互
- 环境变量配置：
  - `CUBE_API_URL`：CubeAPI 地址（默认 `http://localhost:3000`）
  - `CUBE_API_KEY`：API 密钥（本地部署使用 `dummy`）
  - `CUBE_TEMPLATE_ID`：沙箱模板 ID

### 7.3 核心操作

| 操作 | API | 说明 |
|------|-----|------|
| 创建沙箱 | POST /api/sandboxes | 基于模板创建 MicroVM 实例 |
| 执行代码 | POST /api/sandboxes/:id/run | 在沙箱内执行代码 |
| 销毁沙箱 | DELETE /api/sandboxes/:id | 销毁沙箱实例 |
| 快照 | POST /api/sandboxes/:id/snapshot | 创建快照（待 Cube 原生支持） |
| 回滚 | POST /api/sandboxes/:id/rollback | 回滚到快照（待 Cube 原生支持） |

### 7.4 沙箱初始化流程

```
创建沙箱实例
    │
    ↓
安装 Node.js 环境
    │
    ↓
Clone 预装项目 (preloaded_projects)
    │
    ↓
安装项目依赖
    │
    ↓
创建初始快照
    │
    ↓
沙箱就绪 (idle)
```

---

## 八、Tauri 桌面打包方案

### 8.1 架构

```
┌──────────────────────────────────┐
│         Tauri 应用                │
│  ┌────────────┐ ┌─────────────┐ │
│  │ WebView    │ │ Rust 后端    │ │
│  │ (Next.js)  │ │ (系统调用)   │ │
│  └─────┬──────┘ └──────┬──────┘ │
│        │                │        │
│  ┌─────▼────────────────▼──────┐ │
│  │      Go 后端 (子进程)        │ │
│  │      (端口 8080)             │ │
│  └─────────────────────────────┘ │
└──────────────────────────────────┘
```

### 8.2 打包配置

- **应用名**：Multica Workflow
- **包标识**：com.multica.workflow
- **目标平台**：
  - macOS：`.dmg` (Apple Silicon + Intel)
  - Windows：`.exe` / `.msi`
- **窗口配置**：1280×800，最小 1024×600

### 8.3 启动流程

1. Tauri 启动 → 拉起 Go 后端子进程
2. Go 后端连接 PostgreSQL + 初始化
3. WebView 加载 Next.js 前端
4. 前端通过 localhost:8080 调用后端 API

---

## 九、部署方案

### 9.1 开发模式

```bash
# 终端 1：启动后端
cd backend && go run cmd/server/main.go

# 终端 2：启动前端
cd frontend && pnpm dev

# 访问 http://localhost:3000
```

### 9.2 生产部署

```bash
# 构建前端
cd frontend && pnpm build

# 构建后端
cd backend && go build -o bin/server cmd/server/main.go

# 构建桌面应用
cd tauri && cargo tauri build
```

### 9.3 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| DB_HOST | localhost | PostgreSQL 主机 |
| DB_PORT | 5432 | PostgreSQL 端口 |
| DB_USER | postgres | 数据库用户 |
| DB_PASSWORD | postgres | 数据库密码 |
| DB_NAME | multica_workflow | 数据库名 |
| SERVER_PORT | 8080 | API 端口 |
| CUBE_API_URL | http://localhost:3000 | Cube Sandbox API |
| CUBE_API_KEY | dummy | Cube API 密钥 |
| CUBE_TEMPLATE_ID | | 沙箱模板 ID |

---

## 十、目录结构

```
multica-workflow/
├── backend/                          # Go 后端
│   ├── cmd/server/main.go           # 入口
│   ├── internal/
│   │   ├── config/config.go         # 配置加载
│   │   ├── database/
│   │   │   ├── database.go          # 数据库连接
│   │   │   └── models.go            # 数据模型
│   │   ├── handlers/handlers.go     # API 处理器
│   │   ├── middleware/middleware.go  # 中间件 (CORS/日志)
│   │   └── services/
│   │       └── execution.go         # 执行引擎 + Cube 集成
│   ├── go.mod
│   └── go.sum
│
├── frontend/                         # Next.js 前端
│   ├── app/
│   │   ├── layout.tsx               # 根布局
│   │   ├── ClientLayout.tsx         # 客户端布局 (侧边栏)
│   │   ├── globals.css              # 全局样式
│   │   ├── dashboard/page.tsx       # 执行看板
│   │   ├── tasks/page.tsx           # 任务管理
│   │   ├── sandboxes/page.tsx       # 沙箱管理
│   │   ├── main-agents/page.tsx     # 主流程 Agent
│   │   ├── skills/page.tsx          # Skill 管理
│   │   └── settings/page.tsx        # 设置
│   ├── components/AppLayout.tsx      # 布局组件
│   ├── lib/api.ts                   # API 调用封装
│   ├── package.json
│   ├── tsconfig.json
│   └── next.config.js
│
├── tauri/                            # Tauri 桌面客户端
│   ├── src/main.rs                   # Rust 入口
│   ├── Cargo.toml
│   └── tauri.conf.json              # Tauri 配置
│
├── database/
│   └── schema.sql                    # 数据库建表脚本
│
├── docs/
│   ├── requirements.md              # 需求文档
│   └── technical-design.md          # 技术方案文档
│
└── README.md                         # 项目说明
```

---

## 十一、后续优化方向

| 方向 | 说明 | 优先级 |
|------|------|--------|
| SSE 实时输出 | 执行过程通过 Server-Sent Events 推送到前端 | P0 |
| 沙箱快照回滚 | 等 Cube Sandbox 原生支持后集成 | P1 |
| 执行并发控制 | 限制同时执行的沙箱数量 | P1 |
| Skill 市场 | 支持从远程仓库安装 Skill | P2 |
| 执行报告导出 | 支持导出执行结果为 PDF/Markdown | P2 |
| 多用户权限 | 支持团队协作和权限控制 | P3 |
| WebSocket 控制台 | 沙箱控制台通过 WebSocket 实时交互 | P1 |
