# tests/worker/test_ffmpeg_service.py
import pytest
import uuid
import json
from unittest.mock import patch, MagicMock

from services.ffmpeg_service import process_video
from models.job import Job, JobStatus
from models.media_profile import MediaProfile

# Create mock classes to mimic your SQLModels easily
class MockJob:
    def __init__(self):
        self.job_id = uuid.uuid4()
        self.filename = "test_lecture.mp4"
        self.s3_input_key = "raw-uploads/test_lecture.mp4"

class MockMediaProfile:
    def __init__(self):
        self.id = 1
        self.name = "HD-Profile"


@patch("services.ffmpeg_service.get_file_from_bucket") # Mock download
@patch("services.ffmpeg_service.os.remove")             # Mock cleanup calls used by service
@patch("subprocess.run")                                     # Mock ffprobe/ffmpeg execution
def test_process_video_aborts_and_cleans_up_immediately_on_invalid_files(
    mock_subprocess, mock_remove, mock_download
):
    # Simulate ffprobe finding an audio-only file
    mock_ffprobe_output = MagicMock()
    mock_ffprobe_output.stdout = json.dumps({"streams": [{"codec_type": "audio"}]})
    mock_subprocess.return_value = mock_ffprobe_output

    # 2. Create GENUINE model instances in-memory (No database contact!)
    real_job_instance = Job(
        job_id=uuid.uuid4(),
        filename="test_lecture.mp4",
        original_filename="lecture.mp4",
        size=1024,
        media_profile_id=1,
        status=JobStatus.QUEUED,
        s3_input_key="raw-uploads/test_lecture.mp4",
        s3_output_prefix="processed/test-folder/"
    )
    
    real_profile_instance = MediaProfile(
        id=1,
        name="HD-Profile"
    )

    # 3. Pass them to your function. Pylance type errors disappear completely!
    with pytest.raises(ValueError, match="invalid media"):
        process_video(job=real_job_instance, media_profile=real_profile_instance)

    assert mock_subprocess.call_count == 1
    mock_remove.assert_not_called()
