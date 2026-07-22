import uuid
from datetime import datetime
from .ffmpeg import process_video
from .file_handler import save_video

from models.job_model import Job


TEMPORARY_BUCKET = "temporary"


async def create_job(file, session):
    unique_id = uuid.uuid4()
    created_at = datetime.now()

    filename = f"{unique_id}.{str(file.filename).split('.')[-1]}"

    obj_file_result = await save_video(file, bucket_name=TEMPORARY_BUCKET, filename=filename)

    await process_video(bucket_name=TEMPORARY_BUCKET, obj_name=filename)

    job = Job(
        job_id=unique_id,
        filename=filename,
        original_filename=file.filename,
        size=file.size
    )

    session.add(job)
    session.commit()
    session.refresh(job)

    response = {
        "job_id": str(unique_id),
        "created_at": str(created_at),
        "uploaded_filename": file.filename
    }

    return response
