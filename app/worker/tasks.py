import logging
from datetime import datetime
from sqlmodel import Session

from .celery_app import celery_app
from services.ffmpeg import process_video
from services.job_service import update_job
from services.media_profile_service import get_media_profile_by_id
from models.job import JobStatus, JobUpdate
from core.database import engine


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@celery_app.task(name="process_job")
def process_job(job_id: str, filename: str, src_bucket_name: str, dest_bucket_name: str, media_profile_id: int):
    try:
        with Session(engine) as session:
            created_at = datetime.now()

            media_profile = get_media_profile_by_id(media_profile_id, session)

            if not media_profile:
                return {
                    "detail": "no media profile found"
                }

            process_video(src_bucket_name=src_bucket_name,
                          dest_bucket_name=dest_bucket_name, obj_name=filename, media_profile=media_profile)

            update_job(
                job_id,
                JobUpdate(
                    status=JobStatus.finished,
                    finished_at=datetime.now()
                ),
                session
            )

        response = {
            "job_id": str(job_id),
            "created_at": str(created_at)
        }

        return response
    except Exception as e:
        logger.warning(f"Error while handling the job: {e}")
        return None
