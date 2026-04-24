// ==================== 模型配置 ====================
export interface Model {
  id: number;
  name: string;
  base_url: string;
  model_name: string;
  api_key?: string;
  created_at: string;
  updated_at: string;
}

export interface ModelCreate {
  name: string;
  base_url: string;
  model_name: string;
  api_key?: string;
}

// ==================== 主流程 Agent ====================
export interface MainAgent {
  id: number;
  name: string;
  prompt: string;
  created_at: string;
  updated_at: string;
}

export interface MainAgentCreate {
  name: string;
  prompt: string;
}

// ==================== Skill 管理 ====================
export interface Skill {
  id: number;
  name: string;
  description?: string;
  path: string;
  created_at: string;
  updated_at: string;
}

export interface SkillCreate {
  name: string;
  description?: string;
  path: string;
}

// ==================== 任务管理 ====================
export type TaskStatus = "ready" | "running" | "completed" | "failed";

export interface Task {
  id: number;
  title: string;
  description?: string;
  status: TaskStatus;
  created_at: string;
  updated_at: string;
}

export interface TaskCreate {
  title: string;
  description?: string;
  status?: TaskStatus;
}

// ==================== 沙箱配置（简化版） ====================
export interface Sandbox {
  id: number;
  name: string;
  git_path: string;
  created_at: string;
  updated_at: string;
}

export interface SandboxCreate {
  name: string;
  git_path: string;
}

// ==================== 执行记录 ====================
export type ExecutionStatus = "pending" | "running" | "completed" | "failed";

export interface Execution {
  id: number;
  task_id: number;
  sandbox_id?: number;
  main_agent_id: number;
  model_id: number;
  status: ExecutionStatus;
  execution_count: number;
  created_at: string;
  updated_at: string;
}

export interface ExecutionCreate {
  task_id: number;
  sandbox_id?: number;
  main_agent_id: number;
  model_id: number;
  execution_count?: number;
}

// ==================== 执行输出 ====================
export type OutputType = "log" | "result" | "error";

export interface ExecutionOutput {
  id: number;
  execution_id: number;
  output_type: OutputType;
  content: string;
  created_at: string;
}

// ==================== 对话消息 ====================
export type ChatRole = "user" | "assistant" | "system";

export interface ChatMessage {
  id?: number;
  execution_id?: number;
  role: ChatRole;
  content: string;
  created_at?: string;
}
