from typing import Sequence
from sqlmodel import Session, select

from models import VideoQuality, VideoQualityCreate, VideoQualityUpdate


def get_all_video_qualities(session: Session) -> Sequence[VideoQuality]:
    video_qualities = session.exec(select(VideoQuality)).all()
    return video_qualities


def get_video_quality_by_id(id: int, session: Session) -> VideoQuality | None:
    video_quality = session.exec(
        select(VideoQuality).where(VideoQuality.id == id)).one_or_none()

    return video_quality


def create_video_quality(video_quality: VideoQualityCreate, session: Session) -> VideoQuality:
    new_video_quality = VideoQuality(**video_quality.model_dump())
    session.add(new_video_quality)
    session.commit()
    session.refresh(new_video_quality)

    return new_video_quality


def update_video_quality(id: int, video_quality: VideoQualityUpdate, session: Session) -> VideoQuality | None:
    existing_video_quality = get_video_quality_by_id(id, session)

    if not existing_video_quality:
        return None

    updated_data = video_quality.model_dump(exclude_unset=True)
    for key, value in updated_data.items():
        setattr(existing_video_quality, key, value)

    session.add(existing_video_quality)
    session.commit()
    session.refresh(existing_video_quality)

    return existing_video_quality


def delete_video_quality(id: int, session: Session) -> bool:
    video_quality = get_video_quality_by_id(id, session)

    if not video_quality:
        return False

    session.delete(video_quality)
    session.commit()

    return True


def get_media_profile_video_qualities(media_profile_id: int, session: Session) -> Sequence[VideoQuality]:
    video_qualities = session.exec(
        select(VideoQuality).where(VideoQuality.media_profile_id == media_profile_id)).all()
    return video_qualities
