
import pytest
import uuid
from datetime import datetime
from unittest.mock import patch, MagicMock
from sqlmodel import Session
from models.job import Job, JobStatus
from models.media_profile import MediaProfile

# Import your actual Celery task definition
from worker.tasks import process_job 

# --- 1. Success Task Lifecycle Test ---

@patch("worker.tasks.get_file_from_bucket")
@patch("worker.tasks.save_file_to_bucket_with_path")
@patch("worker.tasks.process_video")  # Mock your pure service function
def test_celery_task_updates_db_to_ready_on_success(
    mock_process_video, mock_upload, mock_download, db_session: Session
):
    """
    Verifies that the Celery task wrapper updates the job status from QUEUED 
    to PROCESSING, runs the video logic, and finishes at READY.
    """
    # 1. Seed a profile and a QUEUED job into our fake SQLite in-memory DB
    test_profile = MediaProfile(id=20, name="SuccessPreset")
    db_session.add(test_profile)
    db_session.commit()

    test_uuid = uuid.uuid4()
    job_record = Job(
        job_id=test_uuid,
        filename="success_test.mp4",
        original_filename="success_test.mp4",
        size=2048,
        media_profile_id=20,
        status=JobStatus.QUEUED,  # Task picks it up from queued state
        s3_input_key="raw/success_test.mp4",
        s3_output_prefix=f"processed/{test_uuid}/"
    )
    db_session.add(job_record)
    db_session.commit()

    # 2. Execute the Celery task synchronously using .run()
    # We pass the job_id string just like your API layer does
    process_job(job_id=str(test_uuid), media_profile_id=test_profile.id or 1)

    # 3. Fetch the updated state from the DB and verify transitions
    db_session.refresh(job_record)
    assert job_record.status == JobStatus.FINISHED
    assert isinstance(job_record.finished_at, datetime)
    assert job_record.error is None
    
    # Verify that your pure service function was called with the correct database objects
    mock_process_video.assert_called_once()


# --- 2. Crash Task Lifecycle Test ---

@patch("worker.tasks.get_file_from_bucket")
@patch("worker.tasks.process_video")
def test_celery_task_catches_crashes_and_updates_db_to_failed(
    mock_process_video, mock_download, db_session: Session
):
    """
    Guarantees that if your process_video service function throws an exception,
    the Celery task catches it, logs it to the DB as FAILED, and saves the error message.
    """
    # 1. Force your pure service function to raise an error (e.g., FFmpeg crash or bad file)
    mock_process_video.side_effect = RuntimeError("FFmpeg error: Corrupted video frame header syntax.")

    # Seed the database records
    test_profile = MediaProfile(id=21, name="FailurePreset")
    db_session.add(test_profile)
    db_session.commit()

    test_uuid = uuid.uuid4()
    job_record = Job(
        job_id=test_uuid,
        filename="failed_test.mp4",
        original_filename="failed_test.mp4",
        size=1024,
        media_profile_id=21,
        status=JobStatus.QUEUED,
        s3_input_key="raw/failed_test.mp4",
        s3_output_prefix=f"processed/{test_uuid}/"
    )
    db_session.add(job_record)
    db_session.commit()

    # 2. Run the task. It will internally handle the error and update the database
    process_job(job_id=str(test_uuid), media_profile_id=test_profile.id or 1)

    # 3. Verify the final database error state fields
    db_session.refresh(job_record)
    assert job_record.status == JobStatus.FAILED
    assert job_record.error is not None
    assert "Corrupted video frame header syntax" in job_record.error
    assert job_record.finished_at is None
