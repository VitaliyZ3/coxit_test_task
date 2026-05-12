import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import engine
from app.models import Base
from app.routers import documents

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_dirs()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="PDF Summary AI",
    description="Upload PDFs and receive AI-generated summaries using OpenAI's API.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(documents.router)
app.mount("/", StaticFiles(directory="app/static", html=True), name="static")
