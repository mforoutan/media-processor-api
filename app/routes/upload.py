from typing import Optional
import uuid
from fastapi import APIRouter, UploadFile, status
from fastapi.responses import JSONResponse

from core.database import SessionDep
from services.job_service import create_job
from services.file_handler import save_file_to_bucket
from models.job import JobCreate
from worker.tasks import process_job
from core.config import settings

router = APIRouter(prefix="/upload")


@router.post("/upload-file")
async def upload_file(media_profile_id: int, file: UploadFile, session: SessionDep, filename: Optional[str] = None):
    content_type = str(file.content_type)
    try:
        if not content_type.startswith("video"):
            raise Exception

        file_extention = str(file.filename).split('.')[-1]

        job_id = uuid.uuid4()
        filename = f"{filename}.{file_extention}" if filename else \
            f"{job_id}.{file_extention}"

        create_job(
            JobCreate(
                job_id=job_id,
                filename=filename,
                original_filename=str(file.filename),
                size=file.size or 0
            ),
            session=session
        )

        tmp_bucket = settings.TEMPORARY_BUCKET
        processed_bucket = settings.PROCESSED_BUCKET

        await save_file_to_bucket(bucket_name=tmp_bucket, filename=filename, file=file)

        process_job.delay(job_id=str(job_id), filename=filename, src_bucket_name=tmp_bucket,
                          dest_bucket_name=processed_bucket, media_profile_id=media_profile_id)

        content = {
            "detail": "Job created!",
            "job_id": str(job_id),
            "filename": filename,

        }
        return JSONResponse(content=content, status_code=status.HTTP_201_CREATED)

    except Exception as e:
        content = {
            "detail": "Wrong file type",
            "error_code": status.HTTP_400_BAD_REQUEST,
            "e": str(e)
        }
        return JSONResponse(content=content, status_code=status.HTTP_400_BAD_REQUEST)
