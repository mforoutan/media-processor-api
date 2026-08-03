from typing import Sequence

from fastapi import APIRouter, HTTPException, status

from core.database import SessionDep
from services.media_profile_service import *
from models import MediaProfile, MediaProfileCreate, MediaProfileRead, MediaProfileUpdate

router = APIRouter(prefix="/media-profile")


@router.get("/", response_model=Sequence[MediaProfileRead])
def get_media_profiles_route(session: SessionDep, limit: int = 10, offset: int = 0) -> Sequence[MediaProfile]:

    media_profiles = get_all_media_profiles(session)

    return media_profiles[offset:offset + limit]


@router.get("/{media_profile_id}/", response_model=MediaProfileRead)
def get_media_profile_route(media_profile_id: int, session: SessionDep) -> MediaProfile | HTTPException:
    media_profile = get_media_profile_by_id(media_profile_id, session)

    if media_profile:
        return media_profile

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                        detail="Media profile did not exist.")


@router.post("/", response_model=MediaProfileRead, status_code=status.HTTP_201_CREATED)
def create_media_profile_route(media_profile: MediaProfileCreate, session: SessionDep) -> MediaProfile:
    new_media_profile = create_media_profile(media_profile, session)

    return new_media_profile


@router.put("/{media_profile_id}/", response_model=MediaProfileRead)
def update_media_profile_route(media_profile_id: int, media_profile: MediaProfileUpdate, session: SessionDep) -> MediaProfile | HTTPException:
    updated_media_profile = update_media_profile(media_profile_id, media_profile, session)

    if updated_media_profile:
        return updated_media_profile

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                        detail="Media profile did not exist.")


@router.delete("/{media_profile_id}/", status_code=status.HTTP_204_NO_CONTENT)
def delete_media_profile_route(media_profile_id: int, session: SessionDep) -> None:
    deleted = delete_media_profile(media_profile_id, session)

    if deleted:
        return None

    # raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
    #                     detail="Media profile did not exist.")