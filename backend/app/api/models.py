from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.schemas import ModelCreate, ModelUpdate, ModelResponse
from app.services.model_service import (
    get_models,
    create_model,
    update_model,
    delete_model,
)

router = APIRouter(prefix="/models")


@router.get("/", response_model=List[ModelResponse])
def get_models_list(db: Session = Depends(get_db)):
    """获取所有模型配置"""
    return get_models(db)


@router.post("/", response_model=ModelResponse)
def create_model_endpoint(model: ModelCreate, db: Session = Depends(get_db)):
    """创建模型配置"""
    return create_model(db, model)


@router.put("/{model_id}", response_model=ModelResponse)
def update_model_endpoint(model_id: int, model: ModelUpdate, db: Session = Depends(get_db)):
    """更新模型配置"""
    try:
        return update_model(db, model_id, model)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{model_id}")
def delete_model_endpoint(model_id: int, db: Session = Depends(get_db)):
    """删除模型配置"""
    try:
        delete_model(db, model_id)
        return {"message": "Model deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
