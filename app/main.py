import logging
from fastapi import FastAPI
from fastapi.concurrency import asynccontextmanager

from core.database import init_db
from core.logger_config import setup_processor_logging

from routes import api_router
from models import Job, MediaProfile, VideoQuality


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Media Processor API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    description="API for processing media files using Celery and FFmpeg."
)

setup_processor_logging()
logger = logging.getLogger("api.processor")

app.include_router(api_router)


@app.get("/")
async def root():
    return {"detail": "Hello World"}


@app.get(
    "/health",
    tags=["System Infrastructure", "Health Check"],
    summary="Health Check Endpoint",
    description="Returns the health status of the API."
)
async def healthcheck():
    logger.info("Health check endpoint called")
    return {"status": "healthy", "service": "media-processor"}
