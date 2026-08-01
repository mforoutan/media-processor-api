import logging
from botocore.exceptions import ClientError
import logging
from typing import Optional
from core.config import settings

from core.s3 import s3_client, s3_public_client

DEFAULT_BUCKET = settings.DEFAULT_BUCKET


logger = logging.getLogger("service.storage")


def create_bucket(bucket_name: str) -> None:
    """Creates a new S3 bucket."""
    try:
        s3_client.create_bucket(Bucket=bucket_name)
        logger.info(f"Bucket '{bucket_name}' created successfully.")
    except ClientError as e:
        logger.error(f"Failed to create bucket '{bucket_name}': {e}")
        pass


def save_file_to_bucket(local_file_path: str, destination_filename: str, bucket: Optional[str] = None) -> str:
    """Uploads a flat file directly to the root of the bucket using boto3."""
    return save_file_to_bucket_with_path(
        local_file_path=local_file_path,
        destination_path=destination_filename,
        bucket=bucket
    )


def save_file_to_bucket_with_path(local_file_path: str, destination_path: str, bucket: Optional[str] = None) -> str:
    """Uploads a local file to a specific structural path (S3 Key) inside a bucket."""
    target_bucket = bucket or DEFAULT_BUCKET
    try:
        logger.info(
            "Initiating binary upload to storage key.",
            extra={"task_step": "s3_upload_start",
                   "s3_key": destination_path, "bucket": target_bucket}
        )

        # Boto3 handles multi-part automatic chunking under the hood
        s3_client.upload_file(local_file_path, target_bucket, destination_path)

        s3_uri = f"s3://{target_bucket}/{destination_path}"
        logger.info("File successfully saved to S3 target bucket destination.", extra={
                    "task_step": "s3_upload_success", "s3_uri": s3_uri})

        return s3_uri

    except ClientError as e:
        logger.error("Boto3 ClientError during upload lifecycle execution.", extra={
                     "task_step": "s3_upload_failed", "error": str(e), "s3_key": destination_path})
        raise e


def get_file_from_bucket(s3_key: str, local_destination_path: str, bucket: Optional[str] = None) -> str:
    """Downloads a target object from the bucket down to local temporary storage."""
    target_bucket = bucket or DEFAULT_BUCKET
    try:
        logger.info("Requesting storage file object download.", extra={
                    "task_step": "s3_download_start", "s3_key": s3_key, "bucket": target_bucket})

        s3_client.download_file(target_bucket, s3_key, local_destination_path)

        logger.info("Storage file successfully copied to local temporary destination.", extra={
                    "task_step": "s3_download_success", "local_path": local_destination_path})
        return local_destination_path

    except ClientError as e:
        logger.error("Boto3 ClientError during download lifecycle execution.", extra={
                     "task_step": "s3_download_failed", "error": str(e), "s3_key": s3_key})
        raise e


def delete_file_from_bucket(s3_key: str, bucket: Optional[str] = None) -> bool:
    """Deletes a target object key path completely from the object storage pool."""
    target_bucket = bucket or DEFAULT_BUCKET
    try:
        logger.info("Executing object purge command key sequence.", extra={
                    "task_step": "s3_delete_start", "s3_key": s3_key, "bucket": target_bucket})

        s3_client.delete_object(Bucket=target_bucket, Key=s3_key)

        logger.info("Storage object purged successfully from target resource tier.", extra={
                    "task_step": "s3_delete_success", "s3_key": s3_key})
        return True

    except ClientError as e:
        logger.error("Failed deleting object from targeted bucket destination.", extra={
                     "task_step": "s3_delete_failed", "error": str(e), "s3_key": s3_key})
        return False


def generate_presigned_upload_url(s3_key: str, expiration: int = 3600, bucket: Optional[str] = None) -> str:
    """Generates a presigned URL for uploading a file to S3."""
    target_bucket = bucket or DEFAULT_BUCKET
    try:
        response = s3_public_client.generate_presigned_url(
            'put_object',
            Params={'Bucket': target_bucket, 'Key': s3_key},
            ExpiresIn=expiration
        )
        logger.info("Presigned upload URL generated successfully.", extra={
                    "task_step": "s3_presigned_url_success", "s3_key": s3_key})
        return response

    except ClientError as e:
        logger.error("Failed generating presigned upload URL.", extra={
                     "task_step": "s3_presigned_url_failed", "error": str(e), "s3_key": s3_key})
        raise e