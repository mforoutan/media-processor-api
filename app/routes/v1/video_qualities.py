from fastapi import APIRouter, HTTPException, status

from models import VideoQuality, VideoQualityRead
from core.database import SessionDep
from services.video_quality_service import *


router = APIRouter(prefix="/video-qualities")


@router.get("/", response_model=Sequence[VideoQualityRead])
def get_video_qualities_route(session: SessionDep, media_profile_id: int | None = None, limit: int = 10, offset: int = 0) -> Sequence[VideoQuality]:
    video_qualities = get_all_video_qualities(session, media_profile_id)

    return video_qualities[offset:offset + limit]


@router.get("/{video_quality_id}", response_model=VideoQualityRead)
def get_video_quality_route(video_quality_id: int, session: SessionDep) -> VideoQuality | HTTPException:
    video_quality = get_video_quality_by_id(video_quality_id, session)

    if video_quality:
        return video_quality

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                        detail="Video quality did not exist.")


@router.post("/", response_model=VideoQualityRead, status_code=status.HTTP_201_CREATED)
def create_video_quality_route(video_quality: VideoQualityCreate, session: SessionDep) -> VideoQuality:
    new_video_quality = create_video_quality(video_quality, session)

    return new_video_quality


@router.put("/{video_quality_id}", response_model=VideoQualityRead)
def update_video_quality_route(video_quality_id: int, video_quality: VideoQualityUpdate, session: SessionDep) -> VideoQuality | HTTPException:
    updated_video_quality = update_video_quality(
        video_quality_id, video_quality, session)

    if updated_video_quality:
        return updated_video_quality

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                        detail="Video quality did not exist.")


@router.delete("/{video_quality_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_video_quality_route(video_quality_id: int, session: SessionDep) -> None:
    deleted = delete_video_quality(video_quality_id, session)

    if deleted:
        return None

    # raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
    #                     detail="Video quality did not exist.")
