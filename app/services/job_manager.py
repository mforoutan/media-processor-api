import uuid
from datetime import datetime


def create_job(file: dict, obj_file_result):
    unique_id = uuid.uuid4()
    created_at = datetime.now()
    response = {**file, "unique_id": unique_id, "created_at": created_at, "obj_file_result": obj_file_result}

    return response
