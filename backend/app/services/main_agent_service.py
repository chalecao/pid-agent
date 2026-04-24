from sqlalchemy.orm import Session
from app.models import MainAgent
from app.schemas import MainAgentCreate, MainAgentUpdate
from typing import List, Optional


def get_main_agents(db: Session) -> List[MainAgent]:
    """获取所有主流程 Agent"""
    return db.query(MainAgent).all()


def get_main_agent(db: Session, agent_id: int) -> Optional[MainAgent]:
    """获取单个主流程 Agent"""
    return db.query(MainAgent).filter(MainAgent.id == agent_id).first()


def create_main_agent(db: Session, agent: MainAgentCreate) -> MainAgent:
    """创建主流程 Agent"""
    db_agent = MainAgent(**agent.model_dump())
    db.add(db_agent)
    db.commit()
    db.refresh(db_agent)
    return db_agent


def update_main_agent(db: Session, agent_id: int, agent: MainAgentUpdate) -> MainAgent:
    """更新主流程 Agent"""
    db_agent = get_main_agent(db, agent_id)
    if not db_agent:
        raise ValueError("Main Agent not found")
    
    for key, value in agent.model_dump(exclude_unset=True).items():
        setattr(db_agent, key, value)
    
    db.commit()
    db.refresh(db_agent)
    return db_agent


def delete_main_agent(db: Session, agent_id: int) -> None:
    """删除主流程 Agent"""
    db_agent = get_main_agent(db, agent_id)
    if not db_agent:
        raise ValueError("Main Agent not found")
    
    db.delete(db_agent)
    db.commit()
