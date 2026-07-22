import uuid
from datetime import datetime

from .ffmpeg import process_video
from .file_handler import save_video


TEMPORARY_BUCKET = "temporary"


async def create_job(file):
    unique_id = uuid.uuid4()
    created_at = datetime.now()

    filename = f"{unique_id}.{str(file.filename).split('.')[-1]}"

    obj_file_result = await save_video(file, bucket_name=TEMPORARY_BUCKET, filename=filename)

    await process_video(bucket_name=TEMPORARY_BUCKET, obj_name=filename)

    response = {
        **file.__dict__,
        "unique_id": unique_id,
        "created_at": created_at,
        "obj_file_result": obj_file_result
    }

    return response
