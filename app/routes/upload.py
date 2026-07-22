from fastapi import APIRouter, UploadFile, status
from fastapi.responses import JSONResponse

from core.database import SessionDep
from services.job_manager import create_job

router = APIRouter(prefix="/upload")


@router.post("/upload-file")
async def upload_file(file: UploadFile, session: SessionDep):
    content_type = str(file.content_type)
    try:
        if not content_type.startswith("video"):
            raise Exception

        response = await create_job(file, session)
        content = {
            "detail": "Job created!",
            **response
        }
        return JSONResponse(content=content, status_code=status.HTTP_201_CREATED)

    except Exception as e:
        content = {
            "detail": "Wrong file type",
            "error_code": status.HTTP_400_BAD_REQUEST
        }
        return JSONResponse(content=content, status_code=status.HTTP_400_BAD_REQUEST)
