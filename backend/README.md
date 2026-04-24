# Multica Agent Workflow - 后端服务

基于 GenericAgent 的 multi-Agent 工作流系统后端服务。

## 功能特性

- 模型配置管理
- 主流程 Agent 管理
- Skill 管理
- 任务管理
- 沙箱配置（本地 Git 目录）
- 执行管理和 SSE 流式输出
- 集成 GenericAgent 执行逻辑

## 技术栈

- FastAPI - Web 框架
- SQLAlchemy - ORM
- PostgreSQL - 数据库
- Pydantic - 数据验证
- GenericAgent - Agent 执行核心

## 快速开始

### 1. 创建虚拟环境

```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

创建 `.env` 文件：

```
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/pid_agent
```

### 4. 创建数据库

```bash
# 连接到 PostgreSQL
psql -U postgres

# 创建数据库
CREATE DATABASE pid_agent;
```

### 5. 运行服务

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

服务将在 http://localhost:8000 启动。
- API 文档：http://localhost:8000/docs
- ReDoc：http://localhost:8000/redoc

## API 端点

### 模型管理
- `GET /api/v1/models` - 获取所有模型
- `POST /api/v1/models` - 创建模型
- `PUT /api/v1/models/{id}` - 更新模型
- `DELETE /api/v1/models/{id}` - 删除模型

### 主流程 Agent
- `GET /api/v1/main-agents` - 获取所有主流程
- `POST /api/v1/main-agents` - 创建主流程
- `PUT /api/v1/main-agents/{id}` - 更新主流程
- `DELETE /api/v1/main-agents/{id}` - 删除主流程

### Skill 管理
- `GET /api/v1/skills` - 获取所有 Skill
- `POST /api/v1/skills` - 安装 Skill
- `DELETE /api/v1/skills/{id}` - 卸载 Skill

### 任务管理
- `GET /api/v1/tasks` - 获取所有任务
- `POST /api/v1/tasks` - 创建任务
- `PUT /api/v1/tasks/{id}` - 更新任务
- `DELETE /api/v1/tasks/{id}` - 删除任务

### 沙箱配置
- `GET /api/v1/sandboxes` - 获取所有沙箱配置
- `POST /api/v1/sandboxes` - 创建沙箱配置
- `PUT /api/v1/sandboxes/{id}` - 更新沙箱配置
- `DELETE /api/v1/sandboxes/{id}` - 删除沙箱配置

### 执行管理
- `GET /api/v1/executions` - 获取所有执行记录
- `POST /api/v1/executions` - 创建执行记录
- `GET /api/v1/executions/{id}` - 获取单个执行记录
- `GET /api/v1/executions/{id}/outputs` - 获取执行输出
- `POST /api/v1/executions/{id}/rerun` - 重跑执行
- `GET /api/v1/executions/{id}/stream` - SSE 流式输出

## 测试

运行测试：

```bash
# 创建测试数据库
psql -U postgres -c "CREATE DATABASE pid_agent_test;"

# 运行测试
pytest tests/
```

## 项目结构

```
backend/
├── app/
│   ├── api/              # API 路由
│   ├── services/         # 业务逻辑层
│   ├── integrations/    # 集成层（GenericAgent）
│   ├── models.py        # SQLAlchemy 模型
│   ├── schemas.py      # Pydantic 模式
│   ├── database.py     # 数据库连接
│   ├── config.py       # 配置管理
│   └── main.py         # 应用入口
├── tests/              # 测试文件
├── alembic/           # 数据库迁移
└── requirements.txt    # 依赖列表
```

## 沙箱配置说明

本系统使用简化的沙箱方案：配置本地 Git 目录路径，在该目录执行操作，利用 Git 跟踪变更。

配置方法：
1. 在沙箱管理页面点击"新增沙箱配置"
2. 输入名称和本地 Git 仓库目录路径（如 `/path/to/your/repo`）
3. 保存配置

执行任务时选择对应的沙箱配置，系统将在该 Git 目录中执行操作，并跟踪文件变更。

## 集成 GenericAgent

系统集成了 GenericAgent 的执行逻辑：

1. 将 GenericAgent 目录添加到 Python 路径
2. 导入 `agent_loop` 和 `LLMClient`
3. 创建 `AgentExecutor` 类封装执行逻辑
4. 支持 Git 变更跟踪

如需使用 GenericAgent，请确保：
1. GenericAgent 目录位于项目根目录
2. GenericAgent 的依赖已安装

## 许可证

MIT
