from datetime import datetime
from enum import Enum

from pydantic import model_validator
from sqlmodel import Field, Relationship, SQLModel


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


class VideoQualityOrientation(str, Enum):
    portrait = "portrait"
    landscape = "landscape"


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


class VideoQualityBase(SQLModel):
    id: int | None = Field(default=None, primary_key=True)
    name: VideoQualityName = Field(index=True)
    orientaion: VideoQualityOrientation = VideoQualityOrientation.landscape
    width: int | None = None
    height: int | None = None
    image_bit_rate: str
    audio_bit_rate: str

    @model_validator(mode="after")
    def set_dimensions_from_name(self):
        w, h = RESOLUTION_BY_NAME[self.name]
        if self.orientaion == VideoQualityOrientation.portrait:
            w, h = h, w
        self.width = w
        self.height = h
        return self


class VideoQuality(VideoQualityBase, table=True):
    media_profile_id: int = Field(foreign_key="mediaprofile.id")

    media_profile: "MediaProfile" = Relationship(
        back_populates="video_qualities")

    created_at: datetime = Field(default=datetime.now())
    updated_at: datetime = Field(default=datetime.now())


class VideoQualityCreate(VideoQualityBase):
    media_profile_id: int

    created_at: datetime = Field(default=datetime.now())
    updated_at: datetime = Field(default=datetime.now())


class VideoQualityUpdate(VideoQualityCreate):
    pass