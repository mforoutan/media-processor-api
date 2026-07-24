from typing import Sequence
from sqlmodel import Session, select

from models import MediaProfile, MediaProfileCreate, MediaProfileUpdate
from models.video_quality import get_video_quality_dimensions


def _order_media_profile_video_qualities(media_profile: MediaProfile) -> MediaProfile:
    media_profile.video_qualities = media_profile.ordered_video_qualities()
    return media_profile


def get_all_media_profiles(session: Session) -> Sequence[MediaProfile]:
    media_profiles = session.exec(select(MediaProfile)).all()
    return [_order_media_profile_video_qualities(media_profile) for media_profile in media_profiles]


def get_media_profile_by_id(id: int, session: Session) -> MediaProfile | None:
    media_profile = session.exec(
        select(MediaProfile).where(MediaProfile.id == id)).one_or_none()

    if not media_profile:
        return None

    return _order_media_profile_video_qualities(media_profile)


def create_media_profile(media_profile: MediaProfileCreate, session: Session) -> MediaProfile:
    new_media_profile = MediaProfile(**media_profile.model_dump())
    session.add(new_media_profile)
    session.commit()
    session.refresh(new_media_profile)

    return _order_media_profile_video_qualities(new_media_profile)


def update_media_profile(id: int, media_profile: MediaProfileUpdate, session: Session) -> MediaProfile | None:
    existing_media_profile = get_media_profile_by_id(id, session)

    if not existing_media_profile:
        return None

    previous_orientation = existing_media_profile.orientation
    updated_data = media_profile.model_dump(exclude_unset=True)
    for key, value in updated_data.items():
        setattr(existing_media_profile, key, value)

    session.add(existing_media_profile)
    session.commit()
    session.refresh(existing_media_profile)

    if "orientation" in updated_data and updated_data["orientation"] != previous_orientation:
        for video_quality in existing_media_profile.video_qualities:
            video_quality.width, video_quality.height = get_video_quality_dimensions(
                video_quality.name,
                existing_media_profile.orientation,
            )
            session.add(video_quality)

        session.commit()

    return _order_media_profile_video_qualities(existing_media_profile)


def delete_media_profile(id: int, session: Session) -> bool:
    media_profile = get_media_profile_by_id(id, session)

    if not media_profile:
        return False

    session.delete(media_profile)
    session.commit()

    return True
