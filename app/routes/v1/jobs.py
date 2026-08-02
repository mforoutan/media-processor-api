import uuid
from fastapi import APIRouter, HTTPException, status


from worker.tasks import process_job
from core.database import SessionDep
from core.config import settings
from models.job import JobCreate, JobUpdate, JobStatus
from services.job_service import create_job, get_job_by_id, update_job
from services.storage_service import generate_presigned_upload_url, get_file_from_bucket,create_bucket

router = APIRouter(prefix="/jobs")


@router.post("", status_code=status.HTTP_201_CREATED)
def create_processing_job(payload: JobCreate, session: SessionDep):
    """
    Step 1 in the video lifecycle. Generates a unique Job UUID, calculates the private S3 paths,
    saves the initial 'PENDING' status to Postgres, and returns a direct-to-S3 presigned upload URL.
    """
    s3_key = f"raw-uploads/{payload.job_id}/{payload.filename}"

    try:
        # Create the temporary bucket if it doesn't exist
        create_bucket(settings.TEMPORARY_BUCKET)

        # Generate the boto3 presigned URL for direct client upload
        presigned_url = generate_presigned_upload_url(
            bucket=settings.TEMPORARY_BUCKET,
            s3_key=s3_key,
            expiration=3600
        )

        create_job(
            JobCreate(
                job_id=payload.job_id,
                filename=payload.filename,
                original_filename=str(payload.original_filename),
                size=payload.size or 0,

                s3_input_key=s3_key,
                s3_output_prefix=f"{payload.job_id}/",
                media_profile_id=payload.media_profile_id,

                content_type=payload.content_type, # not actually used in the DB, but we want to validate it here before we let the job proceed
            ),
            session=session
        )

        return {
            "job_id": payload.job_id,
            "upload_url": presigned_url,
            "s3_key": s3_key,
            "message": "Upload video file binary directly to the upload_url via a PUT request."
        }

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to initialize job: {str(e)}")


@router.post("/{job_id}/start")
def start_processing_job(job_id: str, session: SessionDep):
    """
    Step 2 in the video lifecycle (The Client Callback). Triggered by the client frontend 
    once the S3 direct upload finishes successfully. Fires off the Celery worker task.
    """
    # This update function automatically returns None if the job_id doesn't exist, so we can handle that gracefully
    job = update_job(
        job_id=job_id,
        job_update=JobUpdate(status=JobStatus.QUEUED),
        session=session
    )
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    file = get_file_from_bucket(
        s3_key=job.s3_input_key,
        local_destination_path=f"/tmp/{job.filename}",
        bucket=settings.TEMPORARY_BUCKET
    )
    if not file:
        raise HTTPException(
            status_code=500, detail="Failed to retrieve uploaded file from S3.")

    process_job.delay(job_id=job_id, media_profile_id=job.media_profile_id)

    return {"job_id": job_id, "status": str(job.status.value), "message": "Video has been sent to the processing pipeline."}


@router.get("/{job_id}/status", status_code=status.HTTP_200_OK)
def get_job_status(job_id: str, session: SessionDep):
    """
    Fetches the processing state (PENDING, QUEUED, PROCESSING, READY, FAILED) 
    and rendering completion percentage from the database.
    """
    job = get_job_by_id(job_id=job_id, session=session)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    return {
        "job_id": job.job_id,
        "status": str(job.status),
        "s3_input_key": job.s3_input_key,
        "s3_output_prefix": job.s3_output_prefix,
        "media_profile_id": job.media_profile_id
    }
