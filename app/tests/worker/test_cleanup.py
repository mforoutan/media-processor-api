import pytest
import uuid
from unittest.mock import patch, MagicMock
from models.job import Job, JobStatus
from models.media_profile import MediaProfile
from services.ffmpeg_service import process_video

# --- 1. Success Lifecycle Cleanup Verification ---

@patch("core.services.ffmpeg_service.get_file_from_bucket")
@patch("core.services.ffmpeg_service.save_file_to_bucket_with_path")
@patch("core.services.ffmpeg_service.validate_uploaded_video_file")
@patch("core.services.ffmpeg_service.subprocess.run")
@patch("core.services.ffmpeg_service.shutil.rmtree")
def test_process_video_cleans_up_local_scratchpad_on_successful_completion(
    mock_rmtree, mock_subprocess, mock_validate, mock_upload, mock_download
):
    """
    Ensures that when a video transcode and upload completes perfectly,
    the temporary working directory is thoroughly deleted from disk.
    """
    # Force mock helpers to simulate success strings
    mock_validate.return_value = True
    mock_subprocess.return_value = MagicMock(returncode=0)

    # Instantiate real models in-memory to satisfy type-checking requirements
    job_instance = Job(
        job_id=uuid.uuid4(),
        filename="clean_movie.mp4",
        original_filename="movie.mp4",
        size=5000000,
        media_profile_id=1,
        status=JobStatus.QUEUED,
        s3_input_key="raw/clean_movie.mp4",
        s3_output_prefix="processed/clean-folder/"
    )
    profile_instance = MediaProfile(id=1, name="CleanPreset")

    # Execute the primary processing workflow pipeline
    process_video(job=job_instance, media_profile=profile_instance)

    # Assert that the rmtree deletion cleanup command was executed exactly once
    mock_rmtree.assert_called_once()
    
    # Verify it targeted the correct temporary job execution path identifier
    called_path = mock_rmtree.call_args[0][0]
    assert str(job_instance.job_id) in called_path


# --- 2. Crash State Cleanup Verification ---

@patch("core.services.ffmpeg_service.get_file_from_bucket")
@patch("core.services.ffmpeg_service.validate_uploaded_video_file")
@patch("core.services.ffmpeg_service.subprocess.run")
@patch("core.services.ffmpeg_service.shutil.rmtree")
def test_process_video_cleans_up_local_scratchpad_even_if_ffmpeg_crashes(
    mock_rmtree, mock_subprocess, mock_validate, mock_download
):
    """
    Guarantees that if FFmpeg throws a fatal runtime exception midway through 
    the transcode, the code catches it and still clears the disk space.
    """
    # Pass initial validation but simulate a severe crash during the actual FFmpeg subprocess execution phase
    mock_validate.return_value = True
    
    import subprocess
    mock_subprocess.side_effect = subprocess.CalledProcessError(
        returncode=1, 
        cmd="ffmpeg", 
        stderr="Corrupted bitstream frame detected: Cannot parse input video."
    )

    job_instance = Job(
        job_id=uuid.uuid4(),
        filename="broken_movie.mp4",
        original_filename="broken_movie.mp4",
        size=999999,
        media_profile_id=1,
        status=JobStatus.QUEUED,
        s3_input_key="raw/broken_movie.mp4",
        s3_output_prefix="processed/broken-folder/"
    )
    profile_instance = MediaProfile(id=1, name="CrashPreset")

    # Run the function. It should bubble up the exception, but execute the finally block first.
    with pytest.raises(subprocess.CalledProcessError):
        process_video(job=job_instance, media_profile=profile_instance)

    # CRITICAL: Verify that despite the crash raising an exception, rmtree was STILL executed
    # This confirms your try/finally structure prevents server storage block saturation!
    mock_rmtree.assert_called_once()
    called_path = mock_rmtree.call_args[0][0]
    assert str(job_instance.job_id) in called_path
