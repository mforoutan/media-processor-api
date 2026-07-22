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

        response = await create_job(file)

        return response

    content = {
        "detail": "Wrong file type",
        "error_code": status.HTTP_400_BAD_REQUEST
    }
    return JSONResponse(content=content, status_code=status.HTTP_400_BAD_REQUEST)
