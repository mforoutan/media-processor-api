from typing import Sequence
from sqlmodel import Session, select

from models import MediaProfile, MediaProfileCreate, MediaProfileUpdate


def get_all_media_profiles(session: Session) -> Sequence[MediaProfile]:
    media_profiles = session.exec(select(MediaProfile)).all()
    return media_profiles


def get_media_profile_by_id(id: int, session: Session) -> MediaProfile | None:
    media_profile = session.exec(
        select(MediaProfile).where(MediaProfile.id == id)).one_or_none()

    return media_profile


def create_media_profile(media_profile: MediaProfileCreate, session: Session) -> MediaProfile:
    new_media_profile = MediaProfile(**media_profile.model_dump())
    session.add(new_media_profile)
    session.commit()
    session.refresh(new_media_profile)

    return new_media_profile


def update_media_profile(id: int, media_profile: MediaProfileUpdate, session: Session) -> MediaProfile | None:
    existing_media_profile = get_media_profile_by_id(id, session)

    if not existing_media_profile:
        return None

    updated_data = media_profile.model_dump(exclude_unset=True)
    for key, value in updated_data.items():
        setattr(existing_media_profile, key, value)

    session.add(existing_media_profile)
    session.commit()
    session.refresh(existing_media_profile)

    return existing_media_profile


def delete_media_profile(id: int, session: Session) -> bool:
    media_profile = get_media_profile_by_id(id, session)

    if not media_profile:
        return False

    session.delete(media_profile)
    session.commit()

    return True
