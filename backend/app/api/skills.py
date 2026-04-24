from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.schemas import SkillCreate, SkillUpdate, SkillResponse
from app.services.skill_service import (
    get_skills,
    create_skill,
    delete_skill,
)

router = APIRouter(prefix="/skills")


@router.get("/", response_model=List[SkillResponse])
def get_skills_list(db: Session = Depends(get_db)):
    """获取所有 Skill"""
    return get_skills(db)


@router.post("/", response_model=SkillResponse)
def create_skill_endpoint(skill: SkillCreate, db: Session = Depends(get_db)):
    """安装 Skill"""
    try:
        return create_skill(db, skill)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{skill_id}")
def delete_skill_endpoint(skill_id: int, db: Session = Depends(get_db)):
    """卸载 Skill"""
    try:
        delete_skill(db, skill_id)
        return {"message": "Skill deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
