from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.schemas import TaskCreate, TaskUpdate, TaskResponse
from app.services.task_service import (
    get_tasks,
    create_task,
    update_task,
    delete_task,
)

router = APIRouter(prefix="/tasks")


@router.get("/", response_model=List[TaskResponse])
def get_tasks_list(db: Session = Depends(get_db)):
    """获取所有任务"""
    return get_tasks(db)


@router.post("/", response_model=TaskResponse)
def create_task_endpoint(task: TaskCreate, db: Session = Depends(get_db)):
    """创建任务"""
    return create_task(db, task)


@router.put("/{task_id}", response_model=TaskResponse)
def update_task_endpoint(task_id: int, task: TaskUpdate, db: Session = Depends(get_db)):
    """更新任务"""
    try:
        return update_task(db, task_id, task)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{task_id}")
def delete_task_endpoint(task_id: int, db: Session = Depends(get_db)):
    """删除任务"""
    try:
        delete_task(db, task_id)
        return {"message": "Task deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
