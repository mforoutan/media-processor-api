from io import BytesIO

from fastapi import APIRouter, UploadFile, status
from fastapi.responses import JSONResponse
from minio import Minio

from services.job_manager import create_job
from services.ffmpeg import process_video
from core.config import settings
from core.minio import minio_client

router = APIRouter(prefix="/upload")


bucket_name = "temporary"


@router.post("/upload-file")
async def upload_file(file: UploadFile):
    if str(file.content_type).startswith("video"):
        obj_name = str(file.filename)
        content_length = file.size or 0


        if not minio_client.bucket_exists(bucket_name):
            minio_client.make_bucket(bucket_name)

        await file.seek(0)
        obj_file_result = minio_client.put_object(
            bucket_name,
            obj_name,
            file.file,
            length=content_length,
            content_type=str(file.content_type),
        )

        response = create_job(file.__dict__, obj_file_result)
        # process_video(bucket_name=bucket_name, obj_name=str(file.filename))

        return response

    content = {
        "detail": "wrong file type",
        "error_code": status.HTTP_400_BAD_REQUEST
    }
    return JSONResponse(content=content, status_code=status.HTTP_400_BAD_REQUEST)
