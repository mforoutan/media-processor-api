from datetime import datetime

from sqlmodel import Session

from .celery_app import celery_app
from services.ffmpeg import process_video
from services.job_manager import update_job
from models.job_model import JobUpdate
from core.database import engine


@celery_app.task(name="process_job")
def process_job(job_id: str, filename: str, src_bucket_name: str, dest_bucket_name: str):
    try:    
        with Session(engine) as session:
            created_at = datetime.now()

            process_video(src_bucket_name=src_bucket_name,
                        dest_bucket_name=dest_bucket_name, obj_name=filename)

            update_job(
                job_id,
                JobUpdate(
                    status="completed",
                    completed_at=datetime.now()
                ),
                session
            )

        response = {
            "job_id": str(job_id),
            "created_at": str(created_at)
        }

        return response
    except Exception as e:
        return None
