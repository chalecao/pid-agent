from sqlalchemy.orm import Session
from app.models import Sandbox
from app.schemas import SandboxCreate, SandboxUpdate
from typing import List, Optional


def get_sandboxes(db: Session) -> List[Sandbox]:
    """获取所有沙箱配置"""
    return db.query(Sandbox).all()


def get_sandbox(db: Session, sandbox_id: int) -> Optional[Sandbox]:
    """获取单个沙箱配置"""
    return db.query(Sandbox).filter(Sandbox.id == sandbox_id).first()


def create_sandbox(db: Session, sandbox: SandboxCreate) -> Sandbox:
    """创建沙箱配置（配置本地 Git 目录）"""
    db_sandbox = Sandbox(**sandbox.model_dump())
    db.add(db_sandbox)
    db.commit()
    db.refresh(db_sandbox)
    return db_sandbox


def update_sandbox(db: Session, sandbox_id: int, sandbox: SandboxUpdate) -> Sandbox:
    """更新沙箱配置"""
    db_sandbox = get_sandbox(db, sandbox_id)
    if not db_sandbox:
        raise ValueError("Sandbox not found")
    
    for key, value in sandbox.model_dump(exclude_unset=True).items():
        setattr(db_sandbox, key, value)
    
    db.commit()
    db.refresh(db_sandbox)
    return db_sandbox


def delete_sandbox(db: Session, sandbox_id: int) -> None:
    """删除沙箱配置"""
    db_sandbox = get_sandbox(db, sandbox_id)
    if not db_sandbox:
        raise ValueError("Sandbox not found")
    
    db.delete(db_sandbox)
    db.commit()
