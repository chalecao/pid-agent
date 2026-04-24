"""
pytest 配置和 fixtures
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.main import app
from fastapi.testclient import TestClient


# 使用测试数据库
TEST_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/pid_agent_test"

# 创建测试引擎
test_engine = create_engine(TEST_DATABASE_URL)


@pytest.fixture(scope="session")
def test_engine_fixture():
    """创建测试数据库引擎"""
    Base.metadata.create_all(bind=test_engine)
    yield test_engine
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db_session(test_engine_fixture):
    """创建数据库会话"""
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine_fixture)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)
