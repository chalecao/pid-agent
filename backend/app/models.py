from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, ForeignKey
from sqlalchemy.sql import func
from app.database import Base


class Model(Base):
    """模型配置表"""
    __tablename__ = "models"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, comment="模型名称")
    base_url = Column(String(500), nullable=False, comment="API Base URL")
    model_name = Column(String(100), nullable=False, comment="模型标识符")
    api_key = Column(Text, nullable=True, comment="API Key（加密存储）")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class MainAgent(Base):
    """主流程 Agent 表"""
    __tablename__ = "main_agents"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, comment="主流程名称")
    prompt = Column(Text, nullable=False, comment="执行流程 Prompt")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Skill(Base):
    """Skill 管理表"""
    __tablename__ = "skills"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), unique=True, nullable=False, comment="Skill 名称")
    description = Column(Text, comment="Skill 描述")
    path = Column(String(500), nullable=False, comment="Skill 文件路径")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Task(Base):
    """任务管理表"""
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False, comment="任务标题")
    description = Column(Text, comment="任务描述")
    status = Column(String(50), default="ready", comment="任务状态：ready/running/completed/failed")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Sandbox(Base):
    """沙箱配置表（简化版：本地 Git 目录）"""
    __tablename__ = "sandboxes"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, comment="沙箱名称")
    git_path = Column(String(500), nullable=False, comment="本地 Git 仓库目录路径")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Execution(Base):
    """执行记录表"""
    __tablename__ = "executions"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False, comment="关联任务")
    sandbox_id = Column(Integer, ForeignKey("sandboxes.id"), nullable=True, comment="关联沙箱")
    main_agent_id = Column(Integer, ForeignKey("main_agents.id"), nullable=False, comment="关联主流程")
    model_id = Column(Integer, ForeignKey("models.id"), nullable=False, comment="关联模型")
    status = Column(String(50), default="pending", comment="执行状态：pending/running/completed/failed")
    execution_count = Column(Integer, default=1, comment="执行次数")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class ExecutionOutput(Base):
    """执行输出明细表"""
    __tablename__ = "execution_outputs"
    
    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(Integer, ForeignKey("executions.id"), nullable=False, comment="关联执行记录")
    output_type = Column(String(50), nullable=False, comment="输出类型：log/result/error")
    content = Column(Text, nullable=False, comment="输出内容")
    created_at = Column(DateTime, server_default=func.now())


class ChatMessage(Base):
    """对话消息表 - 与执行记录关联的多轮聊天消息"""
    __tablename__ = "chat_messages"

    id           = Column(Integer, primary_key=True, index=True)
    execution_id = Column(Integer, ForeignKey("executions.id"), nullable=False, comment="关联执行记录")
    role         = Column(String(20), nullable=False, comment="角色：user/assistant/system")
    content      = Column(Text, nullable=False, comment="消息内容")
    created_at   = Column(DateTime, server_default=func.now())
