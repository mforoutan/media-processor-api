from io import BytesIO

from fastapi import APIRouter, UploadFile, status
from fastapi.responses import JSONResponse
from minio import Minio

router = APIRouter(prefix="/upload")
minio_client = Minio(
    "localhost:9000",
    access_key="minioadmin",
    secret_key="minioadmin",
    secure=False,
)
bucket_name = "temporary"


@router.post("/upload-file")
async def upload_file(file: UploadFile):
    if str(file.content_type).startswith("video"):
        file_data = await file.read()
        if not minio_client.bucket_exists(bucket_name):
            minio_client.make_bucket(bucket_name)

        minio_client.put_object(
            bucket_name,
            str(file.filename),
            BytesIO(file_data),
            length=len(file_data),
            content_type=str(file.content_type),
        )

        return file.__dict__

    content = {
        "detail": "wrong file type",
        "error_code": status.HTTP_400_BAD_REQUEST
    }
    return JSONResponse(content=content, status_code=status.HTTP_400_BAD_REQUEST)
