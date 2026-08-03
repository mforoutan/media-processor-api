import logging
from sqlmodel import Session, select


from models import MediaProfile, MediaProfileOrientation
from models.video_quality import VideoQuality, VideoQualityName

logger = logging.getLogger("test_profiles")


def test_create_media_profile(client, db_session: Session):
    payload = {
        "name": "Default Profile",
        "description": "Baseline transcode profile",
        "orientation": "landscape",
        "cover_from_video": 0,
    }

    response = client.post("/api/v1/media-profile/", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["id"] is not None
    assert data["name"] == payload["name"]
    assert data["description"] == payload["description"]
    assert data["orientation"] == payload["orientation"]

    profile = db_session.exec(
        select(MediaProfile).where(MediaProfile.id == data["id"])
    ).one_or_none()
    assert profile is not None
    assert profile.name == payload["name"]


def test_get_media_profiles_route_returns_created_profile(client, db_session: Session):
    profile = MediaProfile(
        name="Listing Profile",
        description="Used to verify the list endpoint",
        orientation=MediaProfileOrientation.landscape,
        cover_from_video=0,
    )
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(profile)

    response = client.get("/api/v1/media-profile/")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == profile.id
    assert data[0]["name"] == profile.name


def test_get_media_profile_route_returns_single_profile(client, db_session: Session):
    profile = MediaProfile(
        name="Read Profile",
        description="Used to verify the detail endpoint",
        orientation=MediaProfileOrientation.portrait,
        cover_from_video=1,
    )
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(profile)

    response = client.get(f"/api/v1/media-profile/{profile.id}/")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == profile.id
    assert data["name"] == profile.name
    assert data["orientation"] == "portrait"


def test_update_media_profile_route_updates_profile(client, db_session: Session):
    profile = MediaProfile(
        name="Update Profile",
        description="Before update",
        orientation=MediaProfileOrientation.landscape,
        cover_from_video=0,
    )
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(profile)

    payload = {
        "name": "Updated Profile",
        "description": "After update",
        "orientation": "portrait",
        "cover_from_video": 1,
    }

    response = client.put(f"/api/v1/media-profile/{profile.id}/", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == payload["name"]
    assert data["description"] == payload["description"]
    assert data["orientation"] == payload["orientation"]
    assert data["cover_from_video"] == payload["cover_from_video"]


def test_delete_media_profile_route_removes_profile(client, db_session: Session):
    profile = MediaProfile(
        name="Delete Profile",
        description="Used to verify deletion",
        orientation=MediaProfileOrientation.landscape,
        cover_from_video=0,
    )
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(profile)

    response = client.delete(f"/api/v1/media-profile/{profile.id}/")

    assert response.status_code == 204

    deleted_profile = db_session.exec(
        select(MediaProfile).where(MediaProfile.id == profile.id)
    ).one_or_none()
    assert deleted_profile is None


def test_get_deleted_media_profile_returns_404(client, db_session: Session):
    profile = MediaProfile(
        name="Missing Profile",
        description="Will be deleted before lookup",
        orientation=MediaProfileOrientation.landscape,
        cover_from_video=0,
    )
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(profile)

    client.delete(f"/api/v1/media-profile/{profile.id}/")

    response = client.get(f"/api/v1/media-profile/{profile.id}/")

    assert response.status_code == 404


def test_add_video_quality_links_properly_to_parent_profile_context(client, db_session: Session):
    """Validates the relational architecture when attaching specific dimensional metrics to a profile."""
    parent_profile = MediaProfile(
        name="Web-Mobile", description="Optimized mobile presets")
    db_session.add(parent_profile)
    db_session.commit()
    db_session.refresh(parent_profile)

    # Payload adjusted to pass exact fields handled by your CRUD endpoints
    quality_payload = {
        "name": "720p",
        "width": 1280,
        "height": 720,
        "image_bit_rate": "2500k",
        "audio_bit_rate": "128k",
        "media_profile_id": parent_profile.id
    }

    response = client.post("/api/v1/video-qualities", json=quality_payload)
    assert response.status_code == 201

    db_session.refresh(parent_profile)
    assert len(parent_profile.video_qualities) == 1
    assert parent_profile.video_qualities[0].name == "720p"
    assert parent_profile.video_qualities[0].image_bit_rate == "2500k"


def test_get_media_profile_returns_complete_child_quality_resolutions_array(client, db_session: Session):
    """Ensures that fetching a profile dynamically outputs its full dimensions mapping array."""

    hd_profile = MediaProfile(name="HD-Standard")
    db_session.add(hd_profile)
    db_session.commit()
    db_session.refresh(hd_profile)

    # Model instantiation updated to pass required parameters
    q_1080p = VideoQuality(name=VideoQualityName._1080p, width=1920, height=1080,
                           image_bit_rate="5000k", audio_bit_rate="192k", media_profile_id=hd_profile.id)
    q_480p = VideoQuality(name=VideoQualityName._480p, width=854, height=480,
                          image_bit_rate="1200k", audio_bit_rate="96k", media_profile_id=hd_profile.id)

    db_session.add(q_1080p)
    db_session.add(q_480p)
    db_session.commit()
    db_session.refresh(q_1080p)
    db_session.refresh(q_480p)

    response = client.get(f"/api/v1/media-profile/{hd_profile.id}/")
    assert response.status_code == 200
    data = response.json()

    assert data["name"] == "HD-Standard"
    assert "video_qualities" in data
    assert len(data["video_qualities"]) == 2

    resolutions = [q["name"] for q in data["video_qualities"]]
    assert "1080p" in resolutions
    assert "480p" in resolutions
