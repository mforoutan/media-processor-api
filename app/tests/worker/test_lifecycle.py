
import pytest
import uuid
from datetime import datetime
from unittest.mock import MagicMock, call, patch
from models.job import Job, JobStatus
from models.media_profile import MediaProfile
from models.job import JobUpdate

# Import your actual Celery task definition
from worker.tasks import process_job 


def _updated_statuses(mock_update_job):
    return [call_args.args[1].status for call_args in mock_update_job.call_args_list]

# --- 1. Success Task Lifecycle Test ---

@patch("worker.tasks.Session")
@patch("worker.tasks.update_job")
@patch("worker.tasks.get_job_by_id")
@patch("worker.tasks.get_media_profile_by_id")
@patch("worker.tasks.process_video")  # Mock your pure service function
def test_celery_task_updates_db_to_ready_on_success(
    mock_process_video, mock_get_media_profile_by_id, mock_get_job_by_id, mock_update_job, mock_session_cls
):
    """
    Verifies that the Celery task wrapper updates the job status from QUEUED 
    to PROCESSING, runs the video logic, and finishes at READY.
    """
    test_uuid = uuid.uuid4()
    test_profile = MediaProfile(id=20, name="SuccessPreset")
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
    mock_session = MagicMock()
    mock_session_cls.return_value.__enter__.return_value = mock_session
    mock_get_media_profile_by_id.return_value = test_profile
    mock_get_job_by_id.return_value = job_record

    # Execute the Celery task synchronously
    process_job(job_id=str(test_uuid), media_profile_id=test_profile.id or 1)

    assert mock_get_media_profile_by_id.call_args == call(test_profile.id or 1, mock_session)
    assert mock_get_job_by_id.call_args == call(str(test_uuid), mock_session)
    assert mock_process_video.call_args == call(job=job_record, media_profile=test_profile)
    assert _updated_statuses(mock_update_job) == [JobStatus.PROCESSING, JobStatus.FINISHED]


# --- 2. Crash Task Lifecycle Test ---

@patch("worker.tasks.Session")
@patch("worker.tasks.update_job")
@patch("worker.tasks.get_job_by_id")
@patch("worker.tasks.get_media_profile_by_id")
@patch("worker.tasks.process_video")
def test_celery_task_catches_crashes_and_updates_db_to_failed(
    mock_process_video, mock_get_media_profile_by_id, mock_get_job_by_id, mock_update_job, mock_session_cls
):
    """
    Guarantees that if your process_video service function throws an exception,
    the Celery task catches it, logs it to the DB as FAILED, and saves the error message.
    """
    mock_process_video.side_effect = RuntimeError("FFmpeg error: Corrupted video frame header syntax.")

    test_uuid = uuid.uuid4()
    test_profile = MediaProfile(id=21, name="FailurePreset")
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
    mock_session = MagicMock()
    mock_session_cls.return_value.__enter__.return_value = mock_session
    mock_get_media_profile_by_id.return_value = test_profile
    mock_get_job_by_id.return_value = job_record

    process_job(job_id=str(test_uuid), media_profile_id=test_profile.id or 1)

    assert mock_get_media_profile_by_id.call_args == call(test_profile.id or 1, mock_session)
    assert mock_get_job_by_id.call_args == call(str(test_uuid), mock_session)
    assert mock_process_video.call_args == call(job=job_record, media_profile=test_profile)
    assert mock_update_job.call_args_list[0][0][0] == str(test_uuid)
    assert mock_update_job.call_args_list[0][0][1].status == JobStatus.PROCESSING
    assert mock_update_job.call_args_list[1][0][0] == str(test_uuid)
    assert mock_update_job.call_args_list[1][0][1].status == JobStatus.FAILED
    assert "Corrupted video frame header syntax" in mock_update_job.call_args_list[1][0][1].error
