import pytest
from unittest.mock import patch, MagicMock


@pytest.fixture(autouse=True)
def mock_celery_delay():
    """Automatically intercepts and mocks all Celery task calls (.delay())."""
    with patch("routes.v1.jobs.process_job.delay") as mock_delay:
        yield mock_delay


@pytest.fixture(autouse=True)
def mock_boto3_presigned_url():
    """Automatically mocks the boto3 presigned URL generator to return a dummy string."""
    with patch("core.s3.s3_public_client.generate_presigned_url") as mock_presign:
        mock_presign.return_value = "https://mock-minio-storage:9000/raw-videos/presigned-mock-token"
        yield mock_presign


@pytest.fixture()
def mock_boto3_head_object():
    """Provides a manual toggle hook to mock verifying file existence in S3 buckets."""
    with patch("core.s3.s3_client.head_object") as mock_head:
        yield mock_head


@pytest.fixture(autouse=True)
def mock_boto3_download_file():
    """Prevents API tests from reaching a real S3 download when a job is started."""
    with patch("core.s3.s3_client.download_file") as mock_download:
        yield mock_download