from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.schemas import MainAgentCreate, MainAgentUpdate, MainAgentResponse
from app.services.main_agent_service import (
    get_main_agents,
    create_main_agent,
    update_main_agent,
    delete_main_agent,
)

router = APIRouter(prefix="/main-agents")


@router.get("/", response_model=List[MainAgentResponse])
def get_main_agents_list(db: Session = Depends(get_db)):
    """获取所有主流程 Agent"""
    return get_main_agents(db)


@router.post("/", response_model=MainAgentResponse)
def create_main_agent_endpoint(agent: MainAgentCreate, db: Session = Depends(get_db)):
    """创建主流程 Agent"""
    return create_main_agent(db, agent)


@router.put("/{agent_id}", response_model=MainAgentResponse)
def update_main_agent_endpoint(agent_id: int, agent: MainAgentUpdate, db: Session = Depends(get_db)):
    """更新主流程 Agent"""
    try:
        return update_main_agent(db, agent_id, agent)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{agent_id}")
def delete_main_agent_endpoint(agent_id: int, db: Session = Depends(get_db)):
    """删除主流程 Agent"""
    try:
        delete_main_agent(db, agent_id)
        return {"message": "Main Agent deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
