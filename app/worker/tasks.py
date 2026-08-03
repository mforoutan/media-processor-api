from datetime import datetime
from sqlmodel import Session

from app.worker.validators import validate_uploaded_video_file

from .celery_app import celery_app, logger
from services.ffmpeg_service import process_video
from services.job_service import update_job, get_job_by_id
from services.media_profile_service import get_media_profile_by_id
from models.job import JobStatus, JobUpdate
from core.database import engine


@celery_app.task(name="process_job")
def process_job(job_id: str, media_profile_id: int):
    with Session(engine) as session:
        try:

            media_profile = get_media_profile_by_id(media_profile_id, session)
            if not media_profile:
                return {
                    "detail": "no media profile found"
                }

            job = get_job_by_id(job_id, session)
            if not job:
                return {
                    "detail": "no job found"
                }

            update_job(
                job_id,
                JobUpdate(
                    status=JobStatus.PROCESSING,
                    finished_at=datetime.now()
                ),
                session
            )


            # Main Operation
            process_video(job=job, media_profile=media_profile)

            update_job(
                job_id,
                JobUpdate(
                    status=JobStatus.FINISHED,
                    finished_at=datetime.now()
                ),
                session
            )

            response = {
                "job_id": str(job_id)
            }

            return response

        except Exception as e:
            err_txt = f"Error while handling the job: {e}"
            update_job(
                job_id,
                JobUpdate(
                    status=JobStatus.FAILED,
                    error=err_txt
                ),
                session
            )
            logger.warning(err_txt)
            return None
