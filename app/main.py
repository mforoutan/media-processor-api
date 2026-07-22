import logging
from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from sqlalchemy import Engine
from sqlmodel import Session, select
from fastapi.concurrency import asynccontextmanager
from tenacity import after_log, before_log, retry, stop_after_attempt, wait_fixed

from core.database import engine
from routes import upload_router


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

max_tries = 60 * 5  # 5 minutes
wait_seconds = 1


@retry(
    stop=stop_after_attempt(max_tries),
    wait=wait_fixed(wait_seconds),
    before=before_log(logger, logging.INFO),
    after=after_log(logger, logging.WARN),
)
def init(db_engine: Engine) -> None:
    try:
        with Session(db_engine) as session:
            # Try to create session to check if DB is awake
            session.exec(select(1))
    except Exception as e:
        logger.error(e)
        raise e


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing service")
    init(engine)
    logger.info("Service finished initializing")
    yield

app = FastAPI()


@app.get("/")
async def root():
    return {"detail": "Hello World"}


@app.get("/health")
async def healthcheck():
    return JSONResponse(content={"detail": "we good baby!"}, status_code=status.HTTP_200_OK)


app.include_router(upload_router)
