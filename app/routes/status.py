from fastapi import APIRouter, HTTPException, status
from models.job_model import Job
from core.database import SessionDep
from services.job_service import get_job_by_id
    
router = APIRouter()



