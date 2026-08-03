import logging
import uuid
import pytest
from sqlmodel import Session, select
from models import MediaProfile
from models.job import Job, JobStatus


logger = logging.getLogger("tests.test_jobs")


@pytest.fixture(autouse=True)
def setup_dummy_media_profile(db_session: Session):
    """Injects a base media profile into the fake memory DB to prevent FK violations."""
    profile = MediaProfile(
        id=1,
        name="Default Test Profile",
        description="Seed profile for job tests",
    )
    db_session.add(profile)
    db_session.commit()


# --- 1. POST /api/v1/jobs (Creation / Initialization Phase) ---


def test_create_job_endpoint_returns_presigned_url_and_persists_pending_state(client, db_session: Session):
    """Verifies the API accurately writes initial states down to our fake SQLite storage layer."""
    job_uuid = str(uuid.uuid4())

    payload = {
        "job_id": job_uuid,
        "filename": "physics_lecture_4k.mp4",
        "original_filename": "physics_lecture_4k.mp4",
        "media_profile_id": 1,
        "content_type": "video/mp4",
        "size": 2310
    }

    # 1. Execute request through the FastAPI test client
    response = client.post("/api/v1/jobs", json=payload)

    # 2. Check the HTTP layer response structure
    assert response.status_code == 201
    data = response.json()
    assert "job_id" in data
    assert "s3_key" in data
    assert data["upload_url"] == "https://mock-minio-storage:9000/raw-videos/presigned-mock-token"

    # Verify accurate record capture in SQLite
    db_record = db_session.exec(
        select(Job).where(Job.job_id == uuid.UUID(job_uuid))).first()
    assert db_record is not None
    assert db_record.status == JobStatus.PENDING
    assert db_record.s3_input_key == data["s3_key"]
    assert db_record.media_profile_id == 1


def test_create_job_rejects_malicious_or_unsupported_mime_types(client, db_session: Session):
    """Ensures Pydantic validators block non-video payload variants at the application border."""
    job_uuid = str(uuid.uuid4())

    bad_payload = {
        "job_id": job_uuid,
        "filename": "malicious_script.exe",
        "original_filename": "malicious_script.exe",
        "size": 2310,
        "media_profile_id": 1,
        "content_type": "application/x-msdownload"  # Violated mime requirement
    }

    response = client.post("/api/v1/jobs", json=bad_payload)

    assert response.status_code == 422
    detail = response.json()["detail"][0]
    assert detail["loc"] == ["body", "content_type"]
    assert detail["msg"] == "Value error, Content type must be a video MIME type"


def test_start_job_successfully_dispatches_task_to_celery_queue(client, db_session: Session, mock_boto3_head_object, mock_celery_delay):
    """Verifies that client callback transitions state to QUEUED and hands task processing to Celery."""
    # Seed an active PENDING job record into our test memory tier
    test_uuid = uuid.uuid4()
    job = Job(
        job_id=test_uuid,
        filename="intro.mp4",
        original_filename="intro.mp4",
        size=1024,
        media_profile_id=1,
        status=JobStatus.PENDING,
        s3_input_key=f"raw-uploads/{test_uuid}/intro.mp4",
        s3_output_prefix=f"processed/{test_uuid}/"
    )
    db_session.add(job)
    db_session.commit()

    # Mock S3 verifying the file successfully exists in the bucket
    mock_boto3_head_object.return_value = {"ContentLength": 1024}

    # Execute the client callback action route
    response = client.post(f"/api/v1/jobs/{test_uuid}/start")

    assert response.status_code == 200
    assert response.json()["status"] == "queued"

    # Assert Celery execution hook fired cleanly
    mock_celery_delay.assert_called_once_with(
        job_id=str(test_uuid), media_profile_id=1)

    # Refresh memory cursor to trace state modification
    db_session.refresh(job)
    assert job.status == JobStatus.QUEUED


def test_start_job_aborts_with_404_if_job_uuid_does_not_exist(client):
    """Ensures hitting the start hook with a missing job UUID gracefully raises an HTTP Exception."""
    fake_uuid = str(uuid.uuid4())
    response = client.post(f"/api/v1/jobs/{fake_uuid}/start")
    assert response.status_code == 404


# --- 3. GET /api/v1/jobs/{job_id}/status (Polling / Query Status Phase) ---

def test_get_job_status_returns_accurate_database_state_strings(client, db_session: Session):
    """Ensures polling status routes safely retrieve currently indexed states from SQLite layer."""
    test_uuid = uuid.uuid4()
    job = Job(
        job_id=test_uuid,
        filename="clip.mov",
        original_filename="clip.mov",
        size=5000000,
        media_profile_id=1,
        status=JobStatus.PROCESSING,  # Mocking active transcode process
        s3_input_key="raw/clip.mov",
        s3_output_prefix="out/clip/"
    )
    db_session.add(job)
    db_session.commit()

    response = client.get(f"/api/v1/jobs/{test_uuid}/status")

    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == str(test_uuid)
    assert data["status"] == "processing"
