from fastapi import UploadFile

from core.minio import minio_client


async def save_video(file: UploadFile, bucket_name: str, filename: str):
    if not minio_client.bucket_exists(bucket_name):
        minio_client.make_bucket(bucket_name)

    await file.seek(0)
    obj_file_result = minio_client.put_object(
        bucket_name,
        filename,
        file.file,
        length=file.size or 0,
        content_type=str(file.content_type),
    )

    return obj_file_result


# TODO: Implement a function to delete a video from the bucket
# TODO: Implement a function to list videos in the bucket
# TODO: Implement a function to get a video from the bucket