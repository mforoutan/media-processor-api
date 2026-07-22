import os
import subprocess
import logging
import shutil
import tempfile

from core.minio import minio_client


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def process_video(bucket_name:str, obj_name:str):
    vid = minio_client.get_object(bucket_name, obj_name)
    logger.info(vid.__dict__)
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(obj_name)[1] or ".mp4") as tmp:
        shutil.copyfileobj(vid, tmp)
        input_path = tmp.name

    subprocess.run(["ffmpeg", "-i", input_path, "-codec", "copy", "-hls_time", "10", "-hls_list_size", "0", "-f", "hls", f"{obj_name}.m3u8"])