from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.schemas import SandboxCreate, SandboxUpdate, SandboxResponse
from app.services.sandbox_service import (
    get_sandboxes,
    create_sandbox,
    update_sandbox,
    delete_sandbox,
)

router = APIRouter(prefix="/sandboxes")


@router.get("/", response_model=List[SandboxResponse])
def get_sandboxes_list(db: Session = Depends(get_db)):
    """获取所有沙箱配置"""
    return get_sandboxes(db)


@router.post("/", response_model=SandboxResponse)
def create_sandbox_endpoint(sandbox: SandboxCreate, db: Session = Depends(get_db)):
    """创建沙箱配置（配置本地 Git 目录）"""
    return create_sandbox(db, sandbox)


@router.put("/{sandbox_id}", response_model=SandboxResponse)
def update_sandbox_endpoint(sandbox_id: int, sandbox: SandboxUpdate, db: Session = Depends(get_db)):
    """更新沙箱配置"""
    try:
        return update_sandbox(db, sandbox_id, sandbox)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{sandbox_id}")
def delete_sandbox_endpoint(sandbox_id: int, db: Session = Depends(get_db)):
    """删除沙箱配置"""
    try:
        delete_sandbox(db, sandbox_id)
        return {"message": "Sandbox deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
