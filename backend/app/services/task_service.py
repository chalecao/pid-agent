from sqlalchemy.orm import Session
from app.models import Task
from app.schemas import TaskCreate, TaskUpdate
from typing import List, Optional


def get_tasks(db: Session) -> List[Task]:
    """获取所有任务"""
    return db.query(Task).all()


def get_task(db: Session, task_id: int) -> Optional[Task]:
    """获取单个任务"""
    return db.query(Task).filter(Task.id == task_id).first()


def create_task(db: Session, task: TaskCreate) -> Task:
    """创建任务"""
    db_task = Task(**task.model_dump())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


def update_task(db: Session, task_id: int, task: TaskUpdate) -> Task:
    """更新任务"""
    db_task = get_task(db, task_id)
    if not db_task:
        raise ValueError("Task not found")
    
    for key, value in task.model_dump(exclude_unset=True).items():
        setattr(db_task, key, value)
    
    db.commit()
    db.refresh(db_task)
    return db_task


def delete_task(db: Session, task_id: int) -> None:
    """删除任务"""
    db_task = get_task(db, task_id)
    if not db_task:
        raise ValueError("Task not found")
    
    db.delete(db_task)
    db.commit()
