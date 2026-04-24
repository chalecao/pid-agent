"""
测试主流程 Agent 管理 API
"""
import pytest


def test_create_main_agent(client, db_session):
    """测试创建主流程 Agent"""
    agent_data = {
        "name": "Test Agent",
        "prompt": "This is a test prompt for the agent."
    }
    response = client.post("/api/v1/main-agents", json=agent_data)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Agent"
    assert "test prompt" in data["prompt"]


def test_get_main_agents(client, db_session):
    """测试获取主流程 Agent 列表"""
    # 先创建一个 Agent
    agent_data = {
        "name": "Test Agent",
        "prompt": "Test prompt"
    }
    client.post("/api/v1/main-agents", json=agent_data)
    
    # 获取列表
    response = client.get("/api/v1/main-agents")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1


def test_update_main_agent(client, db_session):
    """测试更新主流程 Agent"""
    # 先创建一个 Agent
    agent_data = {
        "name": "Test Agent",
        "prompt": "Original prompt"
    }
    create_response = client.post("/api/v1/main-agents", json=agent_data)
    agent_id = create_response.json()["id"]
    
    # 更新 Agent
    update_data = {
        "name": "Updated Agent",
        "prompt": "Updated prompt"
    }
    response = client.put(f"/api/v1/main-agents/{agent_id}", json=update_data)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Agent"
    assert data["prompt"] == "Updated prompt"


def test_delete_main_agent(client, db_session):
    """测试删除主流程 Agent"""
    # 先创建一个 Agent
    agent_data = {
        "name": "Test Agent",
        "prompt": "Test prompt"
    }
    create_response = client.post("/api/v1/main-agents", json=agent_data)
    agent_id = create_response.json()["id"]
    
    # 删除 Agent
    response = client.delete(f"/api/v1/main-agents/{agent_id}")
    assert response.status_code == 200
    
    # 确认已删除
    get_response = client.get(f"/api/v1/main-agents/{agent_id}")
    assert get_response.status_code == 404
