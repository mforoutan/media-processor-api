from typing import Sequence
import uuid
from sqlmodel import Session, select


from models.job import Job, JobCreateDB, JobUpdate


def get_all_jobs(session: Session) -> Sequence[Job]:
    jobs = session.exec(select(Job)).all()

    return jobs


def get_job_by_id(job_id: str, session: Session) -> Job | None:
    job = session.exec(select(Job).where(
        Job.job_id == uuid.UUID(job_id))).one_or_none()

    if job:
        return job

    return None


def create_job(job_create: JobCreateDB, session: Session) -> Job:
    job = Job(
        **job_create.model_dump()
    )
    session.add(job)
    session.commit()
    session.refresh(job)

    return job


def update_job(job_id: str, job_update: JobUpdate, session: Session) -> Job | None:
    job_db = get_job_by_id(job_id=job_id, session=session)

    if not job_db:
        return None

    updated_job = job_update.model_dump(exclude_unset=True)

    for key, value in updated_job.items():
        setattr(job_db, key, value)

    job_db.sqlmodel_update(updated_job)

    session.add(job_db)
    session.commit()
    session.refresh(job_db)

    return job_db
