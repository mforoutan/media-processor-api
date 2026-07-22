import logging
from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from sqlalchemy import Engine
from sqlmodel import Session, select
from fastapi.concurrency import asynccontextmanager
from tenacity import after_log, before_log, retry, stop_after_attempt, wait_fixed

from core.database import init_db
from routes import upload_router
from models.job_model import Job

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)




@app.get("/")
async def root():
    return {"detail": "Hello World"}


@app.get("/health")
async def healthcheck():
    return JSONResponse(content={"detail": "we good baby!"}, status_code=status.HTTP_200_OK)


app.include_router(upload_router)
