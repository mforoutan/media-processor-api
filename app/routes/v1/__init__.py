from fastapi import APIRouter
from .jobs import router as job_router
from .media_profiles import router as media_profile_router
from .video_qualities import router as video_qualities_router



v1_master_router = APIRouter()

v1_master_router.include_router(job_router)
v1_master_router.include_router(media_profile_router)
v1_master_router.include_router(video_qualities_router)