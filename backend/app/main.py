from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import Base, engine

# 先导入模型（确保 metadata 注册表结构）
import app.models  # noqa: F401
# 导入路由
from app.api import models, main_agents, skills, tasks, executions, sandboxes

# 创建 FastAPI 应用
app = FastAPI(
    title=settings.APP_NAME,
    description="基于 GenericAgent 的 Multica Agent 工作流系统",
    version="1.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 创建数据库表（在模型导入之后）
Base.metadata.create_all(bind=engine)

# 注册路由
app.include_router(models.router, prefix=settings.API_V1_STR)
app.include_router(main_agents.router, prefix=settings.API_V1_STR)
app.include_router(skills.router, prefix=settings.API_V1_STR)
app.include_router(tasks.router, prefix=settings.API_V1_STR)
app.include_router(executions.router, prefix=settings.API_V1_STR)
app.include_router(sandboxes.router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    """根路径"""
    return {
        "message": "Multica Agent Workflow API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
def health_check():
    """健康检查"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
