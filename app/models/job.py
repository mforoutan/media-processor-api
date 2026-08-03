from datetime import datetime
from typing import TYPE_CHECKING, Optional
from enum import Enum
import uuid
from pydantic import field_validator
from sqlmodel import Field, SQLModel, Relationship, Enum as SQLModelEnum, Column, Text

if TYPE_CHECKING:
    from models.media_profile import MediaProfile


class JobStatus(str, Enum):
    PENDING = "pending"          # Upload link generated, file not yet on S3
    QUEUED = "queued"            # Client confirmed upload, task in Redis queue
    PROCESSING = "processing"    # Celery worker is running FFmpeg
    FINISHED = "finished"        # Chunks safely in S3, ready for playback
    FAILED = "failed"            # Something crashed


class JobBase(SQLModel):
    filename: str = Field(index=True)
    original_filename: str = Field(index=True)
    size: int


class Job(JobBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    job_id: uuid.UUID = Field(
        default_factory=uuid.uuid4, unique=True, index=True)
    status: JobStatus = Field(
        default=JobStatus.PENDING,
        sa_column=Column(
            SQLModelEnum(
                JobStatus,
                name="jobstatus",
                values_callable=lambda enum_cls: [
                    item.value for item in enum_cls],
            ),
            nullable=False,
            index=True,

        ))
    error: Optional[str] = Field(
        default=None,
        sa_column=Column(
            Text(),
            name="error",
            nullable=True,
        ),
    )

    media_profile_id: int = Field(foreign_key="mediaprofile.id")
    s3_input_key: str = Field(
        description="S3 storage path for raw upload file")
    s3_output_prefix: str = Field(
        description="S3 target directory prefix for processed chunks")

    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    finished_at: datetime | None = Field(default=None)

    media_profile: "MediaProfile" = Relationship(back_populates="jobs")

class JobCreateRequest(JobBase):
    job_id: uuid.UUID = Field(unique=True)
    content_type: str

    media_profile_id: int = Field(foreign_key="mediaprofile.id")

    @field_validator("content_type")
    def validate_content_type(cls, v):
        if not v.startswith("video/"):
            raise ValueError("Content type must be a video MIME type")
        return v


class JobCreateDB(JobBase):
    job_id: uuid.UUID = Field(unique=True)
    error: Optional[str] = None

    media_profile_id: int = Field(foreign_key="mediaprofile.id")
    s3_input_key: str = Field(
        description="S3 storage path for raw upload file")
    s3_output_prefix: str = Field(
        description="S3 target directory prefix for processed chunks")

    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class JobUpdate(SQLModel):
    status: JobStatus
    error: Optional[str] = None

    updated_at: Optional[datetime] = Field(default_factory=datetime.now)
    finished_at: datetime | None = Field(default=None)
