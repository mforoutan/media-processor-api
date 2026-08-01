import boto3
from botocore.config import Config

from .config import settings


s3_client = boto3.client(
    's3',
    endpoint_url=settings.S3_ENDPOINT_URL,
    aws_access_key_id=settings.S3_ACCESS_KEY,
    aws_secret_access_key=settings.S3_SECRET_KEY,
    config=Config(signature_version='s3v4') # Forces standard secure signature parsing
)

s3_public_client = boto3.client(
    's3',
    endpoint_url=settings.S3_PUBLIC_ENDPOINT_URL,
    aws_access_key_id=settings.S3_ACCESS_KEY,
    aws_secret_access_key=settings.S3_SECRET_KEY,
    config=Config(signature_version='s3v4') # Forces standard secure signature parsing
)