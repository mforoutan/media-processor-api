from datetime import datetime

from .celery_app import celery_app
from services.ffmpeg import process_video
from core.config import settings

@celery_app.task(name="process_job")
def process_job(job_id: str, filename: str, src_bucket_name:str, dest_bucket_name:str):
    created_at = datetime.now()

    process_video(src_bucket_name=src_bucket_name, dest_bucket_name=dest_bucket_name, obj_name=filename)

    response = {
        "job_id": str(job_id),
        "created_at": str(created_at)
    }

    return response
