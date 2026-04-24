"""
测试执行管理 API
"""
import pytest


def test_create_execution(client, db_session):
    """测试创建执行记录"""
    # 先创建依赖对象
    model_data = {"name": "Test Model", "base_url": "https://api.test.com", "model_name": "test-model"}
    model_response = client.post("/api/v1/models", json=model_data)
    model_id = model_response.json()["id"]
    
    agent_data = {"name": "Test Agent", "prompt": "Test prompt"}
    agent_response = client.post("/api/v1/main-agents", json=agent_data)
    agent_id = agent_response.json()["id"]
    
    task_data = {"title": "Test Task", "description": "Test description"}
    task_response = client.post("/api/v1/tasks", json=task_data)
    task_id = task_response.json()["id"]
    
    # 创建执行记录
    execution_data = {
        "task_id": task_id,
        "main_agent_id": agent_id,
        "model_id": model_id,
        "execution_count": 1
    }
    response = client.post("/api/v1/executions", json=execution_data)
    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == task_id
    assert data["status"] == "pending"


def test_get_executions(client, db_session):
    """测试获取执行记录列表"""
    # 先创建依赖对象和执行记录
    model_data = {"name": "Test Model", "base_url": "https://api.test.com", "model_name": "test-model"}
    model_response = client.post("/api/v1/models", json=model_data)
    model_id = model_response.json()["id"]
    
    agent_data = {"name": "Test Agent", "prompt": "Test prompt"}
    agent_response = client.post("/api/v1/main-agents", json=agent_data)
    agent_id = agent_response.json()["id"]
    
    task_data = {"title": "Test Task", "description": "Test description"}
    task_response = client.post("/api/v1/tasks", json=task_data)
    task_id = task_response.json()["id"]
    
    execution_data = {
        "task_id": task_id,
        "main_agent_id": agent_id,
        "model_id": model_id
    }
    client.post("/api/v1/executions", json=execution_data)
    
    # 获取列表
    response = client.get("/api/v1/executions")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1


def test_get_execution(client, db_session):
    """测试获取单个执行记录"""
    # 先创建依赖对象和执行记录
    model_data = {"name": "Test Model", "base_url": "https://api.test.com", "model_name": "test-model"}
    model_response = client.post("/api/v1/models", json=model_data)
    model_id = model_response.json()["id"]
    
    agent_data = {"name": "Test Agent", "prompt": "Test prompt"}
    agent_response = client.post("/api/v1/main-agents", json=agent_data)
    agent_id = agent_response.json()["id"]
    
    task_data = {"title": "Test Task", "description": "Test description"}
    task_response = client.post("/api/v1/tasks", json=task_data)
    task_id = task_response.json()["id"]
    
    execution_data = {
        "task_id": task_id,
        "main_agent_id": agent_id,
        "model_id": model_id
    }
    create_response = client.post("/api/v1/executions", json=execution_data)
    execution_id = create_response.json()["id"]
    
    # 获取单个执行记录
    response = client.get(f"/api/v1/executions/{execution_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == execution_id


def test_rerun_execution(client, db_session):
    """测试重跑执行"""
    # 先创建依赖对象和执行记录
    model_data = {"name": "Test Model", "base_url": "https://api.test.com", "model_name": "test-model"}
    model_response = client.post("/api/v1/models", json=model_data)
    model_id = model_response.json()["id"]
    
    agent_data = {"name": "Test Agent", "prompt": "Test prompt"}
    agent_response = client.post("/api/v1/main-agents", json=agent_data)
    agent_id = agent_response.json()["id"]
    
    task_data = {"title": "Test Task", "description": "Test description"}
    task_response = client.post("/api/v1/tasks", json=task_data)
    task_id = task_response.json()["id"]
    
    execution_data = {
        "task_id": task_id,
        "main_agent_id": agent_id,
        "model_id": model_id
    }
    create_response = client.post("/api/v1/executions", json=execution_data)
    execution_id = create_response.json()["id"]
    
    # 重跑执行
    response = client.post(f"/api/v1/executions/{execution_id}/rerun")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "pending"
