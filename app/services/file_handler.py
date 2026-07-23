from typing import List

from fastapi import UploadFile
from minio.deleteobjects import DeleteObject

from core.minio import minio_client


async def save_file_to_bucket(bucket_name: str, filename: str, file: UploadFile):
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


def save_file_to_bucket_with_path(bucket_name: str, obj_name: str, path: str):
    if not minio_client.bucket_exists(bucket_name):
        minio_client.make_bucket(bucket_name)

    obj = minio_client.fput_object(bucket_name, obj_name, path)

    return obj


def get_file_from_bucket(bucket_name: str, obj_name: str):
    try:
        file = minio_client.get_object(bucket_name, obj_name)

        return file

    except Exception as e:
        pass


def delete_file_from_bucket(bucket_name:str, obj_names:str | List[str]):
    try:
        delete_obj_list: List[DeleteObject] = []
        for item in obj_names:
            delete_obj_item = DeleteObject(name=item)
            delete_obj_list.append(delete_obj_item)

        minio_client.remove_objects(bucket_name=bucket_name, delete_object_list=delete_obj_list)

    except Exception as E:
        pass


# TODO: Implement a function to list videos in the bucket
