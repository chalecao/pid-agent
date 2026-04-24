from sqlalchemy.orm import Session
from app.models import Model
from app.schemas import ModelCreate, ModelUpdate
from typing import List


def get_models(db: Session) -> List[Model]:
    """获取所有模型配置"""
    return db.query(Model).all()


def get_model(db: Session, model_id: int) -> Model:
    """获取单个模型配置"""
    return db.query(Model).filter(Model.id == model_id).first()


def create_model(db: Session, model: ModelCreate) -> Model:
    """创建模型配置"""
    db_model = Model(**model.model_dump())
    db.add(db_model)
    db.commit()
    db.refresh(db_model)
    return db_model


def update_model(db: Session, model_id: int, model: ModelUpdate) -> Model:
    """更新模型配置"""
    db_model = get_model(db, model_id)
    for key, value in model.model_dump(exclude_unset=True).items():
        setattr(db_model, key, value)
    db.commit()
    db.refresh(db_model)
    return db_model


def delete_model(db: Session, model_id: int) -> None:
    """删除模型配置"""
    db_model = get_model(db, model_id)
    db.delete(db_model)
    db.commit()
