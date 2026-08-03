from datetime import datetime
from typing import TYPE_CHECKING
from enum import Enum

from sqlmodel import Field, Relationship, SQLModel



if TYPE_CHECKING:
    from models.video_quality import VideoQuality,VideoQualityRead
    from models.job import Job


class MediaProfileOrientation(str, Enum):
    portrait = "portrait"
    landscape = "landscape"


def sort_video_qualities(
    video_qualities: list["VideoQuality"],
    orientation: MediaProfileOrientation,
) -> list["VideoQuality"]:
    sort_attr = "height" if orientation == MediaProfileOrientation.landscape else "width"
    return sorted(video_qualities, key=lambda video_quality: getattr(video_quality, sort_attr) or 0)


class MediaProfileBase(SQLModel):
    name: str = Field(index=True)
    description: str | None = Field(default=None)
    orientation: MediaProfileOrientation = Field(
        default=MediaProfileOrientation.landscape)

    cover_from_video: int = Field(default=0)

    # TODO: add watermark support


class MediaProfile(MediaProfileBase, table=True):
    id: int | None = Field(default=None, primary_key=True)

    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    video_qualities: list["VideoQuality"] = Relationship(
        back_populates="media_profile"
    )
    jobs: list["Job"] = Relationship(back_populates="media_profile")

    def ordered_video_qualities(self) -> list["VideoQuality"]:
        return sort_video_qualities(list(self.video_qualities), self.orientation)


class MediaProfileCreate(MediaProfileBase):
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class MediaProfileUpdate(MediaProfileCreate):
    pass


class MediaProfileRead(MediaProfileBase):
    id: int | None
    created_at: datetime
    updated_at: datetime
    video_qualities: list["VideoQualityRead"]


from models.video_quality import VideoQualityRead


MediaProfileRead.model_rebuild(_types_namespace=globals())
