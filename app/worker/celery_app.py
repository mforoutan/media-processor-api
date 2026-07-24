from celery import Celery

from core.config import settings

celery_app = Celery("tasks", broker=settings.CELERY_BROKER_URL,
                    backend=settings.CELERY_RESULT_BACKEND)


# Limit to 1 concurrent task to prevent resource exhaustion
celery_app.conf.worker_concurrency = 1
celery_app.conf.worker_prefetch_multiplier = 1
celery_app.conf.task_acks_late = True

from . import tasks