import logging
from celery import Celery
from celery.signals import worker_process_init

from core.config import settings
from core.logger_config import setup_processor_logging

celery_app = Celery("tasks", broker=settings.CELERY_BROKER_URL,
                    backend=settings.CELERY_RESULT_BACKEND)

logger = logging.getLogger("celery.worker")

# Hook into Celery's process initialization signal to load custom JSON format rules
@worker_process_init.connect
def configure_workers(*args, **kwargs):
    setup_processor_logging()


# Limit to 1 concurrent task to prevent resource exhaustion
celery_app.conf.worker_concurrency = 1
celery_app.conf.worker_prefetch_multiplier = 1
celery_app.conf.task_acks_late = True

from . import tasks