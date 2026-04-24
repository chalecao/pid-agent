from sqlalchemy.orm import Session
from app.models import Skill
from app.schemas import SkillCreate, SkillUpdate
from typing import List, Optional


def get_skills(db: Session) -> List[Skill]:
    """获取所有 Skill"""
    return db.query(Skill).all()


def get_skill(db: Session, skill_id: int) -> Optional[Skill]:
    """获取单个 Skill"""
    return db.query(Skill).filter(Skill.id == skill_id).first()


def create_skill(db: Session, skill: SkillCreate) -> Skill:
    """安装 Skill"""
    # 检查是否已存在
    existing = db.query(Skill).filter(Skill.name == skill.name).first()
    if existing:
        raise ValueError("Skill already exists")
    
    db_skill = Skill(**skill.model_dump())
    db.add(db_skill)
    db.commit()
    db.refresh(db_skill)
    return db_skill


def delete_skill(db: Session, skill_id: int) -> None:
    """卸载 Skill"""
    db_skill = get_skill(db, skill_id)
    if not db_skill:
        raise ValueError("Skill not found")
    
    db.delete(db_skill)
    db.commit()
