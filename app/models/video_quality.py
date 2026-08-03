from datetime import datetime
from enum import Enum
import re
from typing import TYPE_CHECKING

from pydantic import field_validator
from sqlmodel import Field, Relationship, SQLModel

from models.media_profile import MediaProfileOrientation

if TYPE_CHECKING:
    from models.media_profile import MediaProfile


class VideoQualityName(str, Enum):
    _144p = "144p"
    _240p = "240p"
    _360p = "360p"
    _480p = "480p"  # SD
    _640p = "640p"
    _720p = "720p"  # HD
    _1080p = "1080p"  # FHD
    _2160p = "2160p"  # 2K
    _4320p = "4320p"  # 4K


RESOLUTION_BY_NAME = {
    VideoQualityName._144p: (256, 144),
    VideoQualityName._240p: (426, 240),
    VideoQualityName._360p: (640, 360),
    VideoQualityName._480p: (854, 480),
    VideoQualityName._640p: (1138, 640),
    VideoQualityName._720p: (1280, 720),
    VideoQualityName._1080p: (1920, 1080),
    VideoQualityName._2160p: (3840, 2160),
    VideoQualityName._4320p: (7680, 4320)
}


# Strict parsing regex matching integers with optional k/m suffixes
BITRATE_PATTERN = re.compile(r"^\d+(?:[kKmM])?$")


def validate_and_convert_bitrate(value: str, is_video: bool) -> str:
    """Core logic to sanitize, calculate, and bound string bitrate options."""
    if not value:
        raise ValueError("Bitrate string value cannot be empty.")

    clean_str = str(value).strip()

    # 1. Structural Syntax Check
    if not BITRATE_PATTERN.match(clean_str):
        raise ValueError(
            f"Must be an integer optionally followed by 'k' or 'm' (e.g., '4000k', '5M'). Passed: '{value}'")

    # 2. Extract unit suffix and numeric value
    match = re.search(r"([kKmM])$", clean_str)
    unit = match.group(1).lower() if match else None
    numeric_val = int(re.sub(r"[kKmM]$", "", clean_str))

    # 3. Unit Normalization
    normalized_kbps = numeric_val * 1000 if unit == "m" else numeric_val

    # 4. Safe Engineering Boundary Checks
    if is_video:
        if not (200 <= normalized_kbps <= 50000):
            raise ValueError(
                f"Video bitrate {normalized_kbps}k is out of safe bounds (200k - 50000k).")
    else:
        if not (64 <= normalized_kbps <= 512):
            raise ValueError(
                f"Audio bitrate {normalized_kbps}k is out of safe bounds (64k - 512k).")

    return f"{normalized_kbps}k"


def get_video_quality_dimensions(
    name: VideoQualityName,
    orientation: MediaProfileOrientation = MediaProfileOrientation.landscape,
) -> tuple[int, int]:
    width, height = RESOLUTION_BY_NAME[name]

    if orientation == MediaProfileOrientation.portrait:
        width, height = height, width

    return width, height


class VideoQualityBase(SQLModel):
    name: VideoQualityName = Field(index=True)
    width: int | None = None
    height: int | None = None
    image_bit_rate: str
    audio_bit_rate: str

    @field_validator("image_bit_rate")
    @classmethod
    def check_video_bitrate(cls, v: str) -> str:
        # Pydantic intercepts the incoming raw value and converts it cleanly
        return validate_and_convert_bitrate(v, is_video=True)

    # Pydantic field validator for Audio Bitrate
    @field_validator("audio_bit_rate")
    @classmethod
    def check_audio_bitrate(cls, v: str) -> str:
        return validate_and_convert_bitrate(v, is_video=False)


class VideoQuality(VideoQualityBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    media_profile_id: int = Field(foreign_key="mediaprofile.id")

    media_profile: "MediaProfile" = Relationship(
        back_populates="video_qualities")

    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class VideoQualityCreate(VideoQualityBase):
    media_profile_id: int

    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class VideoQualityUpdate(VideoQualityCreate):
    pass


class VideoQualityRead(VideoQualityBase):
    id: int | None
    media_profile_id: int

    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)