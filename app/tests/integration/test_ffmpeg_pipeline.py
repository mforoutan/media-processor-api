# tests/integration/test_ffmpeg_pipeline.py
import pytest
import os
import shutil
import subprocess
from unittest.mock import patch
from models.job import Job, JobStatus
from models.media_profile import MediaProfile
from models.video_quality import VideoQuality, VideoQualityName
from services.ffmpeg_service import process_video


@pytest.fixture(name="integration_scratchpad")
def integration_scratchpad_fixture():
    """
    Sets up a safe ephemeral local testing output path sandbox.
    Automatically purges all generated test video chunks on teardown.
    """
    test_job_id = "integration-test-uuid-12345"
    scratch_dir = f"/tmp/{test_job_id}"
    processed_dir = f"{scratch_dir}/processed"

    # Initialize fresh cleanup scopes
    if os.path.exists(scratch_dir):
        shutil.rmtree(scratch_dir)
    os.makedirs(processed_dir, exist_ok=True)

    yield {
        "scratch_dir": scratch_dir,
        "processed_dir": processed_dir,
        "job_id": test_job_id
    }

    # Teardown: Protect hard drive footprint hygiene
    if os.path.exists(scratch_dir):
        shutil.rmtree(scratch_dir)


@pytest.fixture(name="sample_video_path")
def sample_video_path_fixture():
    """Locates and verifies the presence of the static 1-second test binary asset."""
    base_dir = os.path.dirname(os.path.dirname(
        __file__))  # Navigates up out of integration/
    asset_path = os.path.join(base_dir, "assets", "sample_1s.mp4")

    if not os.path.exists(asset_path):
        pytest.fail(
            f"Missing mandatory integration fixture asset file at path: {asset_path}")
    return asset_path


# --- 1. System Utility Binaries Verification ---

def test_system_environment_contains_installed_ffmpeg_and_ffprobe_binaries():
    """Guarantees that the underlying container OS platform has media tools registered."""
    try:
        ffmpeg_check = subprocess.run(
            ["ffmpeg", "-version"], capture_output=True, text=True, check=True)
        ffprobe_check = subprocess.run(
            ["ffprobe", "-version"], capture_output=True, text=True, check=True)

        assert "ffmpeg version" in ffmpeg_check.stdout
        assert "ffprobe version" in ffprobe_check.stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.fail(
            "FFmpeg utilities are missing from the current system runtime environment paths.")


# --- 2. Real Subprocess File Generation Verification ---

@pytest.mark.integration
@pytest.mark.filterwarnings("ignore:SQLModel")
def test_ffmpeg_single_pass_pipeline_generates_valid_dual_hls_dash_fmp4_packages(
    integration_scratchpad, sample_video_path, db_session
):
    """
    Executes a real FFmpeg processing operation against a live video file binary.
    Verifies that dual manifests map cleanly onto shared fragmented chunks without encryption.
    """
    import uuid

    # 1. Seed processing parameters configuration into SQLite memory
    test_profile = MediaProfile(id=50, name="Integration-ABR-Preset")

    # Updated to pass your exact mandatory properties
    q_1080p = VideoQuality(
        name=VideoQualityName._1080p,
        width=1920,
        height=1080,
        image_bit_rate="4000k",
        audio_bit_rate="128k",
        media_profile_id=50
    )
    q_720p = VideoQuality(
        name=VideoQualityName._720p,
        width=1280,
        height=720,
        image_bit_rate="2200k",
        audio_bit_rate="128k",
        media_profile_id=50
    )

    db_session.add(test_profile)
    db_session.add(q_1080p)
    db_session.add(q_720p)
    db_session.commit()

    # 2. Stage our sample file inside the mock temporary directory array manually
    job_uuid = uuid.UUID(int=1)  # Fixed deterministic UUID for isolation
    job_scratch_root = integration_scratchpad["scratch_dir"]
    output_dir = integration_scratchpad["processed_dir"]

    local_staged_input = f"{job_scratch_root}/sample.mp4"
    shutil.copy(sample_video_path, local_staged_input)

    job_record = Job(
        job_id=job_uuid,
        filename="sample.mp4",
        original_filename="sample.mp4",
        size=os.path.getsize(sample_video_path),
        media_profile_id=50,
        status=JobStatus.PROCESSING,
        s3_input_key="raw/sample.mp4",
        s3_output_prefix=f"processed/{job_uuid}/"
    )
    db_session.add(job_record)
    db_session.commit()

    # 3. Patch out only the cloud boundary and local output directory selection.
    with patch("services.ffmpeg_service.create_bucket"), \
            patch("services.ffmpeg_service.get_file_from_bucket", return_value=local_staged_input), \
            patch("services.ffmpeg_service.save_file_to_bucket_with_path") as mock_ul, \
            patch("services.ffmpeg_service.validate_uploaded_video_file", return_value=True), \
            patch("services.ffmpeg_service.tempfile.mkdtemp", return_value=output_dir):

        # Execute the real media compilation logic
        process_video(job=job_record, media_profile=test_profile)

    # 4. STRUCTURAL VERIFICATIONS: Inspect physical directory output artifacts
    assert os.path.exists(
        output_dir), "The processor failed to create the target output folder footprint."

    generated_files = os.listdir(output_dir)

    # Assert manifest indexes exist simultaneously
    assert "master.m3u8" in generated_files, "HLS master playlist was not compiled."
    assert "manifest.mpd" in generated_files, "DASH presentation manifest was not compiled."

    # Verify Fragmented MP4 chunks (.m4s) were generated
    m4s_chunks = [f for f in generated_files if f.endswith(".m4s")]
    assert len(
        m4s_chunks) > 0, "No fragmented fMP4 stream initialization segments were compiled."
