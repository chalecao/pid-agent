"""
测试任务管理 API
"""
import pytest


def test_create_task(client, db_session):
    """测试创建任务"""
    task_data = {
        "title": "Test Task",
        "description": "This is a test task.",
        "status": "ready"
    }
    response = client.post("/api/v1/tasks", json=task_data)
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Test Task"
    assert data["status"] == "ready"


def test_get_tasks(client, db_session):
    """测试获取任务列表"""
    # 先创建一个任务
    task_data = {
        "title": "Test Task",
        "description": "Test description"
    }
    client.post("/api/v1/tasks", json=task_data)
    
    # 获取列表
    response = client.get("/api/v1/tasks")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1


def test_update_task(client, db_session):
    """测试更新任务"""
    # 先创建一个任务
    task_data = {
        "title": "Test Task",
        "description": "Original description"
    }
    create_response = client.post("/api/v1/tasks", json=task_data)
    task_id = create_response.json()["id"]
    
    # 更新任务
    update_data = {
        "title": "Updated Task",
        "status": "completed"
    }
    response = client.put(f"/api/v1/tasks/{task_id}", json=update_data)
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Task"
    assert data["status"] == "completed"


def test_delete_task(client, db_session):
    """测试删除任务"""
    # 先创建一个任务
    task_data = {
        "title": "Test Task",
        "description": "Test description"
    }
    create_response = client.post("/api/v1/tasks", json=task_data)
    task_id = create_response.json()["id"]
    
    # 删除任务
    response = client.delete(f"/api/v1/tasks/{task_id}")
    assert response.status_code == 200
    
    # 确认已删除
    get_response = client.get(f"/api/v1/tasks/{task_id}")
    assert get_response.status_code == 404
