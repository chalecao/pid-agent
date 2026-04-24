from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
import json

from app.database import get_db
from app.schemas import (ExecutionCreate, ExecutionUpdate, ExecutionResponse,
                         ExecutionOutputResponse, ChatRequest, ChatResponse)
from app.services.execution_service import (
    get_executions,
    get_execution,
    create_execution,
    update_execution,
    run_execution_async,
    rerun_execution,
    get_execution_outputs,
    stream_execution_output,
    # Chat functions
    send_chat_message_sync,
    stream_chat_output,
    push_chat_event,
)

router = APIRouter(prefix="/executions")


@router.get("/", response_model=List[ExecutionResponse])
def get_executions_list(db: Session = Depends(get_db)):
    """获取所有执行记录"""
    return get_executions(db)


@router.post("/", response_model=ExecutionResponse)
def create_execution_endpoint(execution: ExecutionCreate, db: Session = Depends(get_db)):
    """创建执行记录（新建执行）"""
    try:
        return create_execution(db, execution)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{execution_id}", response_model=ExecutionResponse)
def get_execution_endpoint(execution_id: int, db: Session = Depends(get_db)):
    """获取单个执行记录"""
    execution = get_execution(db, execution_id)
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    return execution


@router.get("/{execution_id}/outputs", response_model=List[ExecutionOutputResponse])
def get_execution_outputs_endpoint(execution_id: int, db: Session = Depends(get_db)):
    """获取执行输出明细"""
    return get_execution_outputs(db, execution_id)


@router.post("/{execution_id}/run")
def run_execution_endpoint(execution_id: int, db: Session = Depends(get_db)):
    """启动/运行执行（异步）"""
    try:
        return run_execution_async(db, execution_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{execution_id}/rerun")
def rerun_execution_endpoint(execution_id: int, db: Session = Depends(get_db)):
    """重跑执行（清除旧输出，重新启动）"""
    try:
        return rerun_execution(db, execution_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{execution_id}/stream")
def stream_execution_endpoint(execution_id: int, db: Session = Depends(get_db)):
    """SSE 流式输出执行日志"""
    return stream_execution_output(execution_id, db)


# ==================== Chat 对话接口 ====================

@router.post("/{execution_id}/chat", response_model=ChatResponse)
def chat_endpoint(execution_id: int, request: ChatRequest, db: Session = Depends(get_db)):
    """
    发送聊天消息（非流式，直接返回回复）

    前端也可用 /chat/stream 接口获得 SSE 流式体验。
    此接口用于简单场景或测试。
    """
    try:
        result = send_chat_message_sync(db, execution_id, request.message)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        return ChatResponse(status="error", error=str(e))


@router.post("/{execution_id}/chat/send")
def chat_send_endpoint(execution_id: int, request: ChatRequest, db: Session = Depends(get_db)):
    """
    发送聊天消息（异步 + SSE 流式推送回复）
    返回后，前端应通过 GET /{id}/chat/stream 接收流式输出。
    """
    execution = get_execution(db, execution_id)
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")

    def _chat_callback(output_type: str, content: str):
        push_chat_event(execution_id, {"type": output_type, "content": content})

    # 在后台线程中执行
    import threading
    def _do_chat():
        from app.database import SessionLocal
        local_db = SessionLocal()
        try:
            send_chat_message_sync(local_db, execution_id, request.message, callback=_chat_callback)
            push_chat_event(execution_id, {"type": "complete"})
        except Exception as e:
            push_chat_event(execution_id, {"type": "error", "content": str(e)})
            push_chat_event(execution_id, {"type": "complete"})
        finally:
            local_db.close()

    thread = threading.Thread(target=_do_chat, daemon=True)
    thread.start()

    return {"status": "started"}


@router.get("/{execution_id}/chat/stream")
def chat_stream_endpoint(execution_id: int, db: Session = Depends(get_db)):
    """SSE 流式接收聊天回复"""
    return stream_chat_output(execution_id, db)
