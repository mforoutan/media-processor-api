import os
import subprocess
import logging
import shutil
import tempfile

from services.file_handler import get_file_from_bucket, save_file_to_bucket_with_path


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)



def _has_audio_stream(input_path: str) -> bool:
    """Check if input file has an audio stream."""
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
             "stream=codec_type", "-of", "default=noprint_wrappers=1:nokey=1:noescaping=1",
             input_path],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0 and "audio" in result.stdout
    except Exception as e:
        logger.warning(f"Could not detect audio stream: {e}")
        return False


def _get_video_quality(input_path: str):
    """Determines the video quality"""
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                "stream=codec_name,profile,width,height,bit_rate", "-of", "default=noprint_wrappers=1", input_path]
        )
    except Exception as e:
        logger.warning(f"Could not determine the video quality: {e}")


def process_video(
    src_bucket_name: str,
    dest_bucket_name: str,
    obj_name: str,
    subtitle_obj_name: str | None = None,
):
    vid = get_file_from_bucket(bucket_name=src_bucket_name, obj_name=obj_name)
    if not vid:
        raise Exception

    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(obj_name)[1] or ".mp4") as tmp:
        shutil.copyfileobj(vid, tmp)
        input_path = tmp.name

    out_dir = tempfile.mkdtemp()
    base_name = os.path.splitext(os.path.basename(obj_name))[0]
    has_audio = _has_audio_stream(input_path)

    try:
        # Encode each quality level sequentially to avoid resource exhaustion
        qualities = [
            ("854:480", "480p"),
            ("1280:720", "720p"),
            ("1920:1080", "1080p"),
        ]



        for scale_res, quality_name in qualities:
            logger.info(f"Encoding {quality_name}...")
            cmd_video = [
                "ffmpeg",
                "-i", input_path,
                "-vf", f"scale={scale_res}",
                "-sn"
            ]
            if has_audio:
                cmd_video.extend(["-c:a", "aac", "-b:a", "128k"])
            else:
                cmd_video.append("-an")

            cmd_video.extend([
                "-c:v", "libx264",
                "-preset", "veryfast",
                "-crf", "23",
                "-hls_time", "10",
                "-hls_playlist_type", "vod",
                "-f", "hls",
                os.path.join(out_dir, f"video-{quality_name}.m3u8"),
            ])

            subprocess.run(cmd_video, check=True, cwd=out_dir)

        if subtitle_obj_name:
            subtitle_file = get_file_from_bucket(
                bucket_name=src_bucket_name, obj_name=subtitle_obj_name)
            if subtitle_file:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".srt") as srt_tmp:
                    shutil.copyfileobj(subtitle_file, srt_tmp)
                    subtitle_input_path = srt_tmp.name

                subtitle_dir = os.path.join(out_dir, "subtitles")
                os.makedirs(subtitle_dir, exist_ok=True)

                cmd_subtitles = [
                    "ffmpeg",
                    "-f", "srt",
                    "-i", subtitle_input_path,
                    "-c:s", "webvtt",
                    os.path.join(subtitle_dir, "subtitles.vtt"),
                ]
                subprocess.run(cmd_subtitles, check=True)

        outputs = []
        for fn in os.listdir(out_dir):
            object_name = os.path.join(base_name, fn)
            obj_path = os.path.join(out_dir, fn)
            save_file_to_bucket_with_path(
                dest_bucket_name, obj_name=object_name, path=obj_path)
            outputs.append(obj_path)

        return outputs
    finally:
        try:
            os.remove(input_path)
        except Exception:
            pass
