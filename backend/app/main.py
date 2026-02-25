import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import auth, projects, repositories, labels, search, system, registry_proxy

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("MiniRegistry 后端启动中...")
    await init_db()
    logger.info("MiniRegistry 后端启动完成")
    yield
    logger.info("MiniRegistry 后端关闭")


app = FastAPI(
    title="MiniRegistry",
    description="轻量级 Docker 镜像仓库管理系统",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(repositories.router)
app.include_router(labels.router)
app.include_router(search.router)
app.include_router(system.router)
app.include_router(registry_proxy.router)


@app.get("/api/v1/health")
async def health_check():
    return {"status": "ok", "service": "mini-registry"}
