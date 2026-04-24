from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


# ==================== Model 模型配置 ====================
class ModelBase(BaseModel):
    name: str
    base_url: str
    model_name: str
    api_key: Optional[str] = None


class ModelCreate(ModelBase):
    pass


class ModelUpdate(BaseModel):
    name: Optional[str] = None
    base_url: Optional[str] = None
    model_name: Optional[str] = None
    api_key: Optional[str] = None


class ModelResponse(ModelBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== Main Agent 主流程 ====================
class MainAgentBase(BaseModel):
    name: str
    prompt: str


class MainAgentCreate(MainAgentBase):
    pass


class MainAgentUpdate(BaseModel):
    name: Optional[str] = None
    prompt: Optional[str] = None


class MainAgentResponse(MainAgentBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== Skill 管理 ====================
class SkillBase(BaseModel):
    name: str
    description: Optional[str] = None
    path: str


class SkillCreate(SkillBase):
    pass


class SkillUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    path: Optional[str] = None


class SkillResponse(SkillBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== Task 任务管理 ====================
class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: Optional[str] = "ready"


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


class TaskResponse(TaskBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== Sandbox 沙箱配置（简化版） ====================
class SandboxBase(BaseModel):
    name: str
    git_path: str


class SandboxCreate(SandboxBase):
    pass


class SandboxUpdate(BaseModel):
    name: Optional[str] = None
    git_path: Optional[str] = None


class SandboxResponse(SandboxBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== Execution 执行记录 ====================
class ExecutionBase(BaseModel):
    task_id: int
    sandbox_id: Optional[int] = None
    main_agent_id: int
    model_id: int
    execution_count: Optional[int] = 1


class ExecutionCreate(ExecutionBase):
    pass


class ExecutionUpdate(BaseModel):
    status: Optional[str] = None


class ExecutionResponse(ExecutionBase):
    id: int
    status: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== Execution Output 执行输出 ====================
class ExecutionOutputBase(BaseModel):
    execution_id: int
    output_type: str
    content: str


class ExecutionOutputCreate(ExecutionOutputBase):
    pass


class ExecutionOutputResponse(ExecutionOutputBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# ==================== Chat 对话消息 ====================
class ChatMessageBase(BaseModel):
    execution_id: int
    role: str  # "user" | "assistant" | "system"
    content: str


class ChatMessageCreate(ChatMessageBase):
    pass


class ChatMessageResponse(ChatMessageBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    message: str  # 用户输入的消息内容


class ChatResponse(BaseModel):
    status: str  # "success" | "error"
    message_id: Optional[int] = None  # 新创建的 user 消息 ID
    assistant_content: Optional[str] = None  # 助手回复（非流式时）
    error: Optional[str] = None
