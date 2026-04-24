from sqlalchemy.orm import Session
from app.models import Execution, ExecutionOutput, ChatMessage, Task, MainAgent, Model, Sandbox
from app.schemas import ExecutionCreate, ExecutionUpdate, ExecutionOutputCreate
from typing import List, Optional
import json
import threading
import time as _time
import queue
from app.integrations.agent_executor import AgentExecutor

# 全局执行状态跟踪（用于 SSE 实时推送）
_active_streams: dict[int, list] = {}  # execution_id -> [event_queue]
_lock = threading.Lock()


def get_executions(db: Session) -> List[Execution]:
    """获取所有执行记录"""
    return db.query(Execution).all()


def get_execution(db: Session, execution_id: int) -> Optional[Execution]:
    """获取单个执行记录"""
    return db.query(Execution).filter(Execution.id == execution_id).first()


def create_execution(db: Session, execution: ExecutionCreate) -> Execution:
    """创建执行记录"""
    # 验证关联对象是否存在
    if not db.query(Task).filter(Task.id == execution.task_id).first():
        raise ValueError("Task not found")
    if not db.query(MainAgent).filter(MainAgent.id == execution.main_agent_id).first():
        raise ValueError("Main Agent not found")
    if not db.query(Model).filter(Model.id == execution.model_id).first():
        raise ValueError("Model not found")
    if execution.sandbox_id and not db.query(Sandbox).filter(Sandbox.id == execution.sandbox_id).first():
        raise ValueError("Sandbox not found")
    
    # 创建执行记录
    db_execution = Execution(**execution.model_dump(), status="pending")
    db.add(db_execution)
    db.commit()
    db.refresh(db_execution)
    
    return db_execution


def update_execution(db: Session, execution_id: int, execution: ExecutionUpdate) -> Execution:
    """更新执行记录"""
    db_execution = get_execution(db, execution_id)
    if not db_execution:
        raise ValueError("Execution not found")
    
    for key, value in execution.model_dump(exclude_unset=True).items():
        setattr(db_execution, key, value)
    
    db.commit()
    db.refresh(db_execution)
    return db_execution


def run_execution(db: Session, execution_id: int) -> dict:
    """运行执行（集成 AgentExecutor），同步阻塞版本"""
    execution = get_execution(db, execution_id)
    if not execution:
        raise ValueError("Execution not found")

    # 获取关联对象
    task = db.query(Task).filter(Task.id == execution.task_id).first()
    main_agent = db.query(MainAgent).filter(MainAgent.id == execution.main_agent_id).first()
    model = db.query(Model).filter(Model.id == execution.model_id).first()
    sandbox = db.query(Sandbox).filter(Sandbox.id == execution.sandbox_id).first() if execution.sandbox_id else None

    # 更新状态为 running
    execution.status = "running"
    db.commit()

    # 推送状态变更到活跃的 SSE 流
    _push_sse_event(execution_id, {"type": "status", "content": "running", "message": "执行开始..."})

    try:
        # 创建 AgentExecutor
        model_config = {
            "base_url": model.base_url,
            "model_name": model.model_name,
            "api_key": model.api_key
        }
        sandbox_path = sandbox.git_path if sandbox else None

        executor = AgentExecutor(model_config, sandbox_path)

        # 定义回调函数（实时推送到 SSE）
        def callback(output_type: str, content: str):
            output = ExecutionOutputCreate(
                execution_id=execution.id,
                output_type=output_type,
                content=content
            )
            add_execution_output(db, output)
            _push_sse_event(execution_id, {"type": output_type, "content": content})

        # 构建完整 prompt：包含任务信息 + MainAgent 流程指令
        task_info = f"[任务] {task.title}\n{task.description or ''}".strip() if task else ""
        if task_info:
            effective_prompt = f"{task_info}\n\n{main_agent.prompt}"
        else:
            effective_prompt = main_agent.prompt

        # 执行任务
        if sandbox_path:
            result = executor.execute_with_git_tracking(
                prompt=effective_prompt,
                git_repo_path=sandbox_path,
                callback=callback
            )
        else:
            result = executor.execute(
                prompt=effective_prompt,
                callback=callback
            )

        # 更新状态为 completed
        execution.status = "completed"
        db.commit()

        _push_sse_event(execution_id, {"type": "status", "content": "completed", "message": "执行完成"})

        # 推送最终生成的结果
        result_content = result.get("content", "") or result.get("result_data", "") or ""
        if result_content:
            callback("result", result_content[:5000] if len(result_content) > 5000 else result_content)

        return {"status": "success", "result": result}

    except Exception as e:
        # 更新状态为 failed
        execution.status = "failed"
        db.commit()

        error_msg = str(e)

        # 添加错误输出
        error_output = ExecutionOutputCreate(
            execution_id=execution.id,
            output_type="error",
            content=error_msg
        )
        add_execution_output(db, error_output)

        _push_sse_event(execution_id, {"type": "error", "content": error_msg})
        _push_sse_event(execution_id, {"type": "status", "content": "failed", "message": f"执行失败: {error_msg}"})

        return {"status": "error", "message": error_msg}


def run_execution_async(db: Session, execution_id: int):
    """异步执行任务（在后台线程中运行）"""
    def _run():
        # 创建独立的数据库会话
        from app.database import SessionLocal
        local_db = SessionLocal()
        try:
            run_execution(local_db, execution_id)
        except Exception as e:
            print(f"Async execution {execution_id} error: {e}")
        finally:
            local_db.close()

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    return {"status": "started", "message": f"执行 {execution_id} 已在后台启动"}


def rerun_execution(db: Session, execution_id: int) -> dict:
    """重跑执行（清除旧输出，重新启动）"""
    db_execution = get_execution(db, execution_id)
    if not db_execution:
        raise ValueError("Execution not found")

    # 清除旧输出
    old_outputs = db.query(ExecutionOutput).filter(
        ExecutionOutput.execution_id == execution_id
    ).all()
    for out in old_outputs:
        db.delete(out)
    db.commit()

    # 重置状态为 pending，然后异步启动
    db_execution.status = "pending"
    db.commit()
    db.refresh(db_execution)

    # 异步启动执行
    run_execution_async(db, execution_id)

    return {"id": execution_id, "status": "pending", "message": "已提交重新执行"}


def get_execution_outputs(db: Session, execution_id: int) -> List[ExecutionOutput]:
    """获取执行输出明细"""
    return db.query(ExecutionOutput).filter(ExecutionOutput.execution_id == execution_id).all()


def add_execution_output(db: Session, output: ExecutionOutputCreate) -> ExecutionOutput:
    """添加执行输出"""
    db_output = ExecutionOutput(**output.model_dump())
    db.add(db_output)
    db.commit()
    db.refresh(db_output)
    return db_output


def stream_execution_output(execution_id: int, db: Session):
    """生成 SSE 实时流式输出"""
    from fastapi.responses import StreamingResponse

    event_queue: queue.Queue = queue.Queue()

    with _lock:
        if execution_id not in _active_streams:
            _active_streams[execution_id] = []
        _active_streams[execution_id].append(event_queue)

    def generate():
        # Push ALL existing history as a single batch message
        # Frontend will use this to REPLACE (not append) its log list
        try:
            local_db = db
            outputs = get_execution_outputs(local_db, execution_id)
            if outputs:
                history_batch = [
                    {
                        "id": o.id,
                        "output_type": o.output_type,
                        "content": o.content,
                        "created_at": o.created_at.isoformat(),
                    }
                    for o in outputs
                ]
                yield f"data: {json.dumps({'type': 'history_batch', 'content': history_batch, 'history': True})}\n\n"

            # Push current status
            exec_obj = get_execution(local_db, execution_id)
            if exec_obj:
                yield f"data: {json.dumps({'type': 'status', 'content': exec_obj.status, 'message': ''})}\n\n"

            # 实时等待新事件（最长 10 分钟）
            start_time = _time.time()
            while _time.time() - start_time < 600:  # 10 min timeout
                try:
                    event = event_queue.get(timeout=2.0)
                    if isinstance(event, dict) and event.get("type") == "__close__":
                        break
                    yield f"data: {json.dumps(event)}\n\n"
                except queue.Empty:
                    # 发送心跳
                    yield f": heartbeat\n\n"

                    # 检查是否已完成/失败
                    local_db.rollback()
                    exec_check = get_execution(local_db, execution_id)
                    if exec_check and exec_check.status in ("completed", "failed"):
                        yield f"data: {json.dumps({'type': 'status', 'content': exec_check.status, 'message': '流结束'})}\n\n"
                        yield f"data: {json.dumps({'type': 'complete'})}\n\n"
                        break

        finally:
            # 清理队列引用
            with _lock:
                if execution_id in _active_streams:
                    if event_queue in _active_streams[execution_id]:
                        _active_streams[execution_id].remove(event_queue)

    return StreamingResponse(generate(), media_type="text/event-stream")


def _push_sse_event(execution_id: int, event_data: dict):
    """将事件推送到所有活跃的 SSE 流"""
    with _lock:
        if execution_id in _active_streams:
            for q in list(_active_streams[execution_id]):
                try:
                    q.put_nowait(event_data)
                except queue.Full:
                    pass


# ==================== Chat 对话功能 ====================

# Chat 专用的 SSE 流 (execution_id + "chat" 后缀区分执行流)
_chat_streams: dict[int, list] = {}
_chat_lock = threading.Lock()


def get_chat_messages(db: Session, execution_id: int) -> List:
    """获取某个执行记录的全部聊天历史"""
    return db.query(ChatMessage).filter(
        ChatMessage.execution_id == execution_id
    ).order_by(ChatMessage.created_at.asc()).all()


def add_chat_message(db: Session, execution_id: int, role: str, content: str) -> ChatMessage:
    """保存一条聊天消息"""
    msg = ChatMessage(execution_id=execution_id, role=role, content=content)
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg


def build_chat_history(db: Session, execution_id: int) -> List[dict]:
    """
    构建对话历史，格式适合 LLM API 使用。

    返回结构:
      - 首条 user 消息: 原始任务 prompt（来自 MainAgent）
      - 如果有 ExecutionOutput(result 类型): 作为 assistant 的初始回复
      - 其后: ChatMessage 中的 user/assistant 对话
    """
    messages = []

    # 获取原始执行信息
    execution = get_execution(db, execution_id)
    if not execution:
        return messages

    main_agent = db.query(MainAgent).filter(MainAgent.id == execution.main_agent_id).first()
    task = db.query(Task).filter(Task.id == execution.task_id).first()

    # 初始用户消息 = 任务描述
    initial_prompt = ""
    if main_agent:
        initial_prompt = main_agent.prompt
    elif task:
        initial_prompt = f"{task.title}\n{task.description or ''}"

    if initial_prompt:
        messages.append({"role": "user", "content": initial_prompt})

    # 查找执行结果作为第一条助手回复
    outputs = db.query(ExecutionOutput).filter(
        ExecutionOutput.execution_id == execution_id,
        ExecutionOutput.output_type.in_(["result", "output"])
    ).limit(5).all()
    if outputs:
        result_text = "\n".join(o.content for o in outputs if o.content.strip())
        if result_text.strip():
            messages.append({"role": "assistant", "content": result_text[:2000]})

    # 加载后续聊天历史
    chat_msgs = get_chat_messages(db, execution_id)
    for m in chat_msgs:
        messages.append({"role": m.role, "content": m.content})

    return messages


def send_chat_message_sync(db: Session, execution_id: int, user_message: str,
                           callback=None) -> dict:
    """
    同步发送聊天消息并获取 Agent 回复。

    :param execution_id: 执行记录 ID
    :param user_message: 用户输入
    :param callback: 流式回调函数 (type, content) -> None
    :return: {"status", "message_id", "assistant_content"}
    """
    execution = get_execution(db, execution_id)
    if not execution:
        raise ValueError("Execution not found")

    # 1. 保存用户消息到 DB
    user_msg = add_chat_message(db, execution_id, "user", user_message)

    # 2. 推送用户消息到 SSE
    if callback:
        callback("user_message", json.dumps({
            "id": user_msg.id,
            "role": "user",
            "content": user_message,
        }, ensure_ascii=False))

    # 3. 获取模型配置
    model = db.query(Model).filter(Model.id == execution.model_id).first()
    if not model:
        raise ValueError("Model not found")

    sandbox = db.query(Sandbox).filter(Sandbox.id == execution.sandbox_id).first() if execution.sandbox_id else None

    # 4. 构建 AgentExecutor 并调用
    model_config = {
        "base_url": model.base_url,
        "model_name": model.model_name,
        "api_key": model.api_key,
    }
    sandbox_path = sandbox.git_path if sandbox else None

    executor = AgentExecutor(model_config, sandbox_path)

    # 5. 构建完整历史上下文
    history = build_chat_history(db, execution_id)

    try:
        # 用 chat() 方法发送（带历史上下文）
        result = executor.chat(
            message=user_message,
            history=history,
            callback=callback
        )

        # 6. 保存助手回复
        assistant_content = result.get("content", "")
        if assistant_content:
            add_chat_message(db, execution_id, "assistant", assistant_content)

        return {
            "status": "success",
            "message_id": user_msg.id,
            "assistant_content": assistant_content,
        }

    except Exception as e:
        error_msg = str(e)
        if callback:
            callback("error", error_msg)
        return {"status": "error", "message_id": user_msg.id, "error": error_msg}


def stream_chat_output(execution_id: int, db: Session):
    """SSE 流式输出聊天回复"""
    from fastapi.responses import StreamingResponse

    event_queue: queue.Queue = queue.Queue()

    with _chat_lock:
        if execution_id not in _chat_streams:
            _chat_streams[execution_id] = []
        _chat_streams[execution_id].append(event_queue)

    def generate():
        try:
            local_db = db
            # 先推送历史聊天记录
            msgs = get_chat_messages(local_db, execution_id)
            history_data = [
                {"id": m.id, "role": m.role, "content": m.content,
                 "created_at": m.created_at.isoformat()}
                for m in msgs
            ]
            yield f"data: {json.dumps({'type': 'chat_history', 'content': history_data})}\n\n"

            start_time = _time.time()
            while _time.time() - start_time < 300:  # 5 min timeout for chat
                try:
                    event = event_queue.get(timeout=2.0)
                    if isinstance(event, dict):
                        etype = event.get("type")
                        if etype == "__close__":
                            break
                        yield f"data: {json.dumps(event)}\n\n"
                        if etype == "complete":
                            break
                except queue.Empty:
                    yield f": heartbeat\n\n"

        finally:
            with _chat_lock:
                if execution_id in _chat_streams:
                    if event_queue in _chat_streams[execution_id]:
                        _chat_streams[execution_id].remove(event_queue)

    return StreamingResponse(generate(), media_type="text/event-stream")


def push_chat_event(execution_id: int, event_data: dict):
    """推送事件到活跃的聊天 SSE 流"""
    with _chat_lock:
        if execution_id in _chat_streams:
            for q in list(_chat_streams[execution_id]):
                try:
                    q.put_nowait(event_data)
                except queue.Full:
                    pass
