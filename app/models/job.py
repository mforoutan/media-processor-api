from datetime import datetime
from typing import Optional
from enum import Enum
import uuid
from sqlmodel import Field, SQLModel


class JobStatus(str, Enum):
    failed = "FAILED"
    queued = "QUEUED"
    finished = "FINISHED"


class JobBase(SQLModel):
    filename: str = Field(index=True)
    original_filename: str = Field(index=True)
    size: int


class Job(JobBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    job_id: uuid.UUID = Field(
        default_factory=uuid.uuid4, unique=True, index=True)
    status: JobStatus = Field(default=JobStatus.queued, index=True)
    error: Optional[str] = None

    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    finished_at: datetime | None = Field(default=None)


class JobCreate(JobBase):
    job_id: uuid.UUID = Field(unique=True)
    error: Optional[str] = None

    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class JobUpdate(SQLModel):
    status: JobStatus
    error: Optional[str] = None

    updated_at: Optional[datetime] = Field(default_factory=datetime.now)
    finished_at: datetime | None = Field(default=None)
