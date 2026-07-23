import os
import subprocess
import logging
import shutil
import tempfile

from services.file_handler import get_file_from_bucket, save_file_to_bucket_with_path


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def process_video(src_bucket_name:str, dest_bucket_name:str, obj_name:str):
    vid = get_file_from_bucket(bucket_name=src_bucket_name, obj_name=obj_name)

    if not vid:
        raise Exception
    
    # write input to a temporary file
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(obj_name)[1] or ".mp4") as tmp:
        shutil.copyfileobj(vid, tmp)
        input_path = tmp.name

    # create a temporary output directory so ffmpeg writes files there
    out_dir = tempfile.mkdtemp()
    base_name = os.path.splitext(os.path.basename(obj_name))[0]
    out_m3u8 = f"{base_name}.m3u8"

    try:
        # run ffmpeg with working directory set to out_dir
        cmd = ["ffmpeg", "-i", input_path, "-codec", "copy", "-hls_time", "10", "-hls_list_size", "0", "-f", "hls", out_m3u8]
        logger.info("Running: %s in %s", " ".join(cmd), out_dir)
        subprocess.run(cmd, check=True, cwd=out_dir)

        # collect generated files
        outputs = []
        for fn in os.listdir(out_dir):
            object_name = os.path.join(os.path.splitext(obj_name)[0], fn)
            obj_path = os.path.join(out_dir, fn)
            save_file_to_bucket_with_path(dest_bucket_name, obj_name=object_name, path=obj_path)
            outputs.append(os.path.join(out_dir, fn))

        return outputs
    finally:
        pass
        # clean up input temp file; keep output files in out_dir for caller to handle
        try:
            os.remove(input_path)

        except Exception:
            pass