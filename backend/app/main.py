from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import health
from app.core.settings import settings
from app.jobs.reconcile import reconcile_orphans
from app.runs.router import router as runs_router
from app.stories.router import router as stories_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await reconcile_orphans()
    yield


app = FastAPI(
    title="Editorial Assistant API",
    openapi_url="/api/openapi.json",
    docs_url="/api/docs",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(runs_router, prefix="/api")
app.include_router(stories_router, prefix="/api")
