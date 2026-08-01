
from pydantic_settings import BaseSettings
from pydantic import PostgresDsn, computed_field
from decouple import config
import redis


class Settings(BaseSettings):
    LOG_LEVEL: str = config("LOG_LEVEL")

    MINIO_ROOT_USER: str = config("MINIO_ROOT_USER")
    MINIO_ROOT_PASSWORD: str = config("MINIO_ROOT_PASSWORD")
    MINIO_HOST: str = config("MINIO_HOST")
    MINIO_PORT: int = config("MINIO_PORT", cast=int)
    
    S3_ENDPOINT_URL:str =config("S3_ENDPOINT_URL")
    S3_PUBLIC_ENDPOINT_URL: str = config("S3_PUBLIC_ENDPOINT_URL")
    S3_ACCESS_KEY: str = config("S3_ACCESS_KEY")
    S3_SECRET_KEY: str = config("S3_SECRET_KEY")

    POSTGRES_DB: str = config("POSTGRES_DB")
    POSTGRES_USER: str = config("POSTGRES_USER")
    POSTGRES_PASSWORD: str = config("POSTGRES_PASSWORD")
    POSTGRES_HOST: str = config("POSTGRES_HOST")
    POSTGRES_PORT: int = config("POSTGRES_PORT", cast=int)

    CELERY_BROKER_URL: str = config("CELERY_BROKER_URL")
    CELERY_RESULT_BACKEND: str = config("CELERY_RESULT_BACKEND")

    @computed_field
    @property
    def POSTGRES_DATABASE_URI(self) -> PostgresDsn:
        return PostgresDsn.build(
            scheme="postgresql+psycopg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            path=self.POSTGRES_DB,
        )

    DEFAULT_BUCKET: str = "default"
    TEMPORARY_BUCKET: str = "temporary"
    PROCESSED_BUCKET: str = "processed"


settings = Settings()
