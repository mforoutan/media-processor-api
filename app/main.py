import logging
from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from fastapi.concurrency import asynccontextmanager

from core.database import init_db
from routes import upload_router, status_router, media_profile_router, video_qualities_router
from models import Job, MediaProfile, VideoQuality

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def root():
    return {"detail": "Hello World"}


@app.get("/health")
async def healthcheck():
    return JSONResponse(content={"detail": "we good baby!"}, status_code=status.HTTP_200_OK)


app.include_router(upload_router)
app.include_router(status_router)
app.include_router(media_profile_router)
app.include_router(video_qualities_router)
