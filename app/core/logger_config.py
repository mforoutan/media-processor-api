import json
import logging
import sys
import time

class JsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON string events."""
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        
        # Inject custom contextual attributes passed via the 'extra' kwarg
        if hasattr(record, "job_id"):
            log_data["job_id"] = record.job_id
        if hasattr(record, "task_step"):
            log_data["task_step"] = record.task_step
        if hasattr(record, "duration_ms"):
            log_data["duration_ms"] = record.duration_ms

        # Include exception tracebacks automatically if an error occurs
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
            
        return json.dumps(log_data)

def setup_processor_logging():
    """Configures the root system logger to stream JSON directly to stdout."""
    root_logger = logging.getLogger()
    
    # Avoid duplicate logs if handlers already exist (common in Celery restarts)
    if not root_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        root_logger.addHandler(handler)
        root_logger.setLevel(logging.INFO)
