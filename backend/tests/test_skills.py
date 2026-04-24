"""
测试 Skill 管理 API
"""
import pytest


def test_create_skill(client, db_session):
    """测试安装 Skill"""
    skill_data = {
        "name": "Test Skill",
        "description": "A test skill",
        "path": "/path/to/skill"
    }
    response = client.post("/api/v1/skills", json=skill_data)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Skill"
    assert data["path"] == "/path/to/skill"


def test_get_skills(client, db_session):
    """测试获取 Skill 列表"""
    # 先创建一个 Skill
    skill_data = {
        "name": "Test Skill",
        "description": "A test skill",
        "path": "/path/to/skill"
    }
    client.post("/api/v1/skills", json=skill_data)
    
    # 获取列表
    response = client.get("/api/v1/skills")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1


def test_delete_skill(client, db_session):
    """测试卸载 Skill"""
    # 先创建一个 Skill
    skill_data = {
        "name": "Test Skill",
        "description": "A test skill",
        "path": "/path/to/skill"
    }
    create_response = client.post("/api/v1/skills", json=skill_data)
    skill_id = create_response.json()["id"]
    
    # 删除 Skill
    response = client.delete(f"/api/v1/skills/{skill_id}")
    assert response.status_code == 200
    
    # 确认已删除
    get_response = client.get(f"/api/v1/skills/{skill_id}")
    assert get_response.status_code == 404


def test_create_duplicate_skill(client, db_session):
    """测试安装重复的 Skill"""
    skill_data = {
        "name": "Duplicate Skill",
        "description": "A test skill",
        "path": "/path/to/skill"
    }
    # 第一次创建
    response1 = client.post("/api/v1/skills", json=skill_data)
    assert response1.status_code == 200
    
    # 第二次创建（应该失败）
    response2 = client.post("/api/v1/skills", json=skill_data)
    assert response2.status_code == 400
