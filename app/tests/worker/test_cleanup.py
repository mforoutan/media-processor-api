import pytest
import uuid
from unittest.mock import MagicMock, call, patch
from models.job import Job, JobStatus
from models.media_profile import MediaProfile
from services.ffmpeg_service import process_video

def _mock_video_quality():
    return MagicMock(
        width=1920,
        height=1080,
        name="1080p",
        image_bit_rate="5000k",
        audio_bit_rate="192k",
    )


def _build_job(filename: str, s3_output_prefix: str) -> Job:
    return Job(
        job_id=uuid.uuid4(),
        filename=filename,
        original_filename=filename,
        size=5000000,
        media_profile_id=1,
        status=JobStatus.QUEUED,
        s3_input_key=f"raw/{filename}",
        s3_output_prefix=s3_output_prefix,
    )


def _build_profile() -> MediaProfile:
    return MediaProfile(id=1, name="Preset")


# --- 1. Success Lifecycle Cleanup Verification ---

def test_process_video_cleans_up_local_scratchpad_on_successful_completion():
    """Ensures the temporary working directory and input file are cleaned up on success."""
    job_instance = _build_job("clean_movie.mp4", "processed/clean-folder/")
    profile_instance = _build_profile()
    quality = _mock_video_quality()

    with patch("services.ffmpeg_service.create_bucket") as mock_create_bucket, \
        patch("services.ffmpeg_service.get_file_from_bucket", return_value="/tmp/source-video.mp4") as mock_download, \
        patch("services.ffmpeg_service.save_file_to_bucket_with_path") as mock_upload, \
        patch("services.ffmpeg_service.validate_uploaded_video_file", return_value=True) as mock_validate, \
        patch("services.ffmpeg_service._has_audio_stream", return_value=False) as mock_has_audio, \
        patch("services.ffmpeg_service._has_subtitle", return_value=False) as mock_has_subtitle, \
        patch("services.ffmpeg_service._get_video_quality", return_value={"width": "1920", "height": "1080"}) as mock_get_video_quality, \
        patch("services.ffmpeg_service.subprocess.run", return_value=MagicMock(returncode=0)) as mock_subprocess, \
        patch("services.ffmpeg_service.os.remove") as mock_remove, \
        patch("services.ffmpeg_service.os.listdir", return_value=[]) as mock_listdir, \
        patch("services.ffmpeg_service.tempfile.NamedTemporaryFile") as mock_named_tempfile, \
        patch("services.ffmpeg_service.tempfile.mkdtemp", return_value="/tmp/ffmpeg-workdir"), \
        patch.object(MediaProfile, "ordered_video_qualities", return_value=[quality]):
        mock_create_bucket.return_value = None
        mock_named_tempfile.return_value.name = "/tmp/source-video.mp4"

        process_video(job=job_instance, media_profile=profile_instance)

    assert mock_remove.call_args_list == [
        call("/tmp/source-video.mp4"),
        call("/tmp/ffmpeg-workdir"),
    ]


# --- 2. Crash State Cleanup Verification ---

def test_process_video_cleans_up_local_scratchpad_even_if_ffmpeg_crashes():
    """Guarantees cleanup still runs when ffmpeg raises during the encode step."""
    job_instance = _build_job("broken_movie.mp4", "processed/broken-folder/")
    profile_instance = _build_profile()
    quality = _mock_video_quality()

    import subprocess

    def crash_on_ffmpeg(*args, **kwargs):
        command = args[0] if args else kwargs.get("args")
        if command and command[0] == "ffmpeg":
            raise subprocess.CalledProcessError(
                returncode=1,
                cmd="ffmpeg",
                stderr="Corrupted bitstream frame detected: Cannot parse input video.",
            )
        return MagicMock(returncode=0)

    with patch("services.ffmpeg_service.create_bucket") as mock_create_bucket, \
        patch("services.ffmpeg_service.get_file_from_bucket", return_value="/tmp/source-video.mp4") as mock_download, \
        patch("services.ffmpeg_service.validate_uploaded_video_file", return_value=True) as mock_validate, \
        patch("services.ffmpeg_service._has_audio_stream", return_value=False) as mock_has_audio, \
        patch("services.ffmpeg_service._has_subtitle", return_value=False) as mock_has_subtitle, \
        patch("services.ffmpeg_service._get_video_quality", return_value={"width": "1920", "height": "1080"}) as mock_get_video_quality, \
        patch("services.ffmpeg_service.subprocess.run", side_effect=crash_on_ffmpeg) as mock_subprocess, \
        patch("services.ffmpeg_service.os.remove") as mock_remove, \
        patch("services.ffmpeg_service.os.listdir", return_value=[]) as mock_listdir, \
        patch("services.ffmpeg_service.tempfile.NamedTemporaryFile") as mock_named_tempfile, \
        patch("services.ffmpeg_service.tempfile.mkdtemp", return_value="/tmp/ffmpeg-workdir"), \
        patch.object(MediaProfile, "ordered_video_qualities", return_value=[quality]):
        mock_create_bucket.return_value = None
        mock_named_tempfile.return_value.name = "/tmp/source-video.mp4"

        with pytest.raises(subprocess.CalledProcessError):
            process_video(job=job_instance, media_profile=profile_instance)

    assert mock_remove.call_args_list == [
        call("/tmp/source-video.mp4"),
        call("/tmp/ffmpeg-workdir"),
    ]
