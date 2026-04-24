"""
测试模型管理 API
"""
import pytest
from app.schemas import ModelCreate


def test_create_model(client, db_session):
    """测试创建模型"""
    model_data = {
        "name": "Test Model",
        "base_url": "https://api.test.com",
        "model_name": "test-model",
        "api_key": "test-key"
    }
    response = client.post("/api/v1/models", json=model_data)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Model"
    assert data["base_url"] == "https://api.test.com"


def test_get_models(client, db_session):
    """测试获取模型列表"""
    # 先创建一个模型
    model_data = {
        "name": "Test Model",
        "base_url": "https://api.test.com",
        "model_name": "test-model"
    }
    client.post("/api/v1/models", json=model_data)
    
    # 获取列表
    response = client.get("/api/v1/models")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1


def test_update_model(client, db_session):
    """测试更新模型"""
    # 先创建一个模型
    model_data = {
        "name": "Test Model",
        "base_url": "https://api.test.com",
        "model_name": "test-model"
    }
    create_response = client.post("/api/v1/models", json=model_data)
    model_id = create_response.json()["id"]
    
    # 更新模型
    update_data = {
        "name": "Updated Model",
        "base_url": "https://api.updated.com"
    }
    response = client.put(f"/api/v1/models/{model_id}", json=update_data)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Model"
    assert data["base_url"] == "https://api.updated.com"


def test_delete_model(client, db_session):
    """测试删除模型"""
    # 先创建一个模型
    model_data = {
        "name": "Test Model",
        "base_url": "https://api.test.com",
        "model_name": "test-model"
    }
    create_response = client.post("/api/v1/models", json=model_data)
    model_id = create_response.json()["id"]
    
    # 删除模型
    response = client.delete(f"/api/v1/models/{model_id}")
    assert response.status_code == 200
    
    # 确认已删除
    get_response = client.get(f"/api/v1/models/{model_id}")
    assert get_response.status_code == 404
