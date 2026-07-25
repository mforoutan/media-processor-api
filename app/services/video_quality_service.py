from typing import Optional, Sequence
from sqlmodel import Session, select

from models import MediaProfile, VideoQuality, VideoQualityCreate, VideoQualityUpdate, MediaProfileOrientation, get_video_quality_dimensions
from .media_profile_service import get_media_profile_by_id


def _get_media_profile_orientation(media_profile_id: int, session: Session) -> MediaProfileOrientation:
    media_profile = get_media_profile_by_id(media_profile_id, session)
    if media_profile:
        return media_profile.orientation

    return MediaProfileOrientation.landscape


def get_all_video_qualities(session: Session, media_profile_id: int | None = None) -> Sequence[VideoQuality]:
    video_qualities = select(VideoQuality)
    if media_profile_id:
        video_qualities = video_qualities.where(
            VideoQuality.media_profile_id == media_profile_id)
    result = session.exec(video_qualities).all()
    return result


def get_video_quality_by_id(id: int, session: Session) -> VideoQuality | None:
    video_quality = session.exec(
        select(VideoQuality).where(VideoQuality.id == id)).one_or_none()

    return video_quality


def create_video_quality(video_quality: VideoQualityCreate, session: Session) -> VideoQuality:
    new_video_quality = VideoQuality(**video_quality.model_dump())
    new_video_quality.width, new_video_quality.height = get_video_quality_dimensions(
        new_video_quality.name,
        _get_media_profile_orientation(
            new_video_quality.media_profile_id, session),
    )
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

    existing_video_quality.width, existing_video_quality.height = get_video_quality_dimensions(
        existing_video_quality.name,
        _get_media_profile_orientation(
            existing_video_quality.media_profile_id, session),
    )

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
    media_profile = session.get(MediaProfile, media_profile_id)
    if not media_profile:
        return []

    return media_profile.ordered_video_qualities()
