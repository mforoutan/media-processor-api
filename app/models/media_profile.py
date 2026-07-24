from datetime import datetime

from sqlmodel import Field, Relationship, SQLModel


class MediaProfileBase(SQLModel):
    id: int | None = Field(default=None, primary_key=True)

    name: str = Field(index=True)
    description: str | None = Field(default=None)

    cover_from_video: int = Field(default=0)

    # TODO: add watermark support


class MediaProfile(MediaProfileBase, table=True):
    created_at: datetime = Field(default=datetime.now())
    updated_at: datetime = Field(default=datetime.now())

    video_qualities: list["VideoQuality"] = Relationship(back_populates="media_profile")

class MediaProfileCreate(MediaProfileBase):
    created_at: datetime = Field(default=datetime.now())
    updated_at: datetime = Field(default=datetime.now())


class MediaProfileUpdate(MediaProfileCreate):
    pass