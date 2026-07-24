import os
import subprocess
import logging
import shutil
import tempfile

from models.media_profile import MediaProfile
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


def _format_cover_timestamp(seconds: int) -> str:
    """Convert seconds into ffmpeg timestamp format."""
    hours, remainder = divmod(max(0, seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.000"


def process_video(
    src_bucket_name: str,
    dest_bucket_name: str,
    obj_name: str,
    media_profile: MediaProfile,
    subtitle_obj_name: str | None = None,
):
    vid = get_file_from_bucket(bucket_name=src_bucket_name, obj_name=obj_name)
    if not vid:
        raise Exception

    qualities = []

    for video_quality in media_profile.ordered_video_qualities():
        qualities.append(
            {
                "scale_res": f"{video_quality.width}:{video_quality.height}",
                "quality_name": video_quality.name,
                "image_bit_rate": video_quality.image_bit_rate,
                "audio_bit_rate": video_quality.audio_bit_rate
            }
        )


    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(obj_name)[1] or ".mp4") as tmp:
        shutil.copyfileobj(vid, tmp)
        input_path = tmp.name

    out_dir = tempfile.mkdtemp()
    base_name = os.path.splitext(os.path.basename(obj_name))[0]
    has_audio = _has_audio_stream(input_path)

    try:
        for quality in qualities:
            logger.info(f"Encoding {quality['quality_name']}...")

            # Base initialization with input file
            cmd_video = [
                "ffmpeg",
                "-i", input_path,
                "-y"
            ]

            # 1. Visual Stream Adjustments
            cmd_video.extend([
                "-vf", f"scale={quality['scale_res']}",
                "-sn"  # Handy: Strips subtitles to prevent chunk alignment errors
            ])

            # 2. Strict Keyframe Alignment (Crucial for unified fMP4/DASH chunks)
            # Assuming 30fps base. For 4-second fragments, GOP (-g) must match: fps * duration
            cmd_video.extend([
            "-keyint_min", "120",
            "-g", "120",
            "-sc_threshold", "0"  # Handy: Forces uniform chunks, prevents scene-cut keyframes
            ])

            # 3. Codecs & Bitrates
            cmd_video.extend([
                "-c:v", "libx264",
                "-b:v", quality['image_bit_rate'],
                "-maxrate", quality['image_bit_rate'],       # Handy: Caps spike bitrates to match target
                "-bufsize", str(int(quality['image_bit_rate'].replace('k', '')) * 2) + 'k' # Handy: VBV buffer control
            ])

            # 4. Audio Stream Handling
            if has_audio:
                cmd_video.extend([
                    "-c:a", "aac",
                    "-b:a", quality['audio_bit_rate']
                ])
            else:
                cmd_video.extend([
                    "-an"  # Strips audio if none exists
                ])

            # 5. Dual Manifest DASH/HLS Muxing Engines
            cmd_video.extend([
                "-f", "dash",
                "-seg_duration", "4",
                "-use_timeline", "1",
                "-use_template", "1",
                "-init_seg_name", "init-$RepresentationID$.mp4",
                "-media_seg_name", "chunk-$RepresentationID$-$Number%05d$.m4s",
                "-hls_playlist", "1",               # Triggers the parallel HLS engine
                "-hls_playlist_type", "vod",        # Kept from your list: Sets HLS playlist type to VOD
                "-hls_master_name", "master.m3u8",  # Kept from your list: Name of the HLS index
                "manifest.mpd"                      # Final output file target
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

        cmd_cover = [
            "ffmpeg", "-y",
            "-ss", _format_cover_timestamp(media_profile.cover_from_video), # media_profile.cover_from_video -> will return an int representing second
            "-i", input_path,               # Input video
            "-frames:v", "1",               # Extract exactly one video frame
            "-q:v", "2",                    # High-quality scale factor (1-31, lower is better quality)
            "-vf", f"scale={qualities[0]['scale_res']}",  # Optional: Scale image to match video dimensions
            "cover.jpg"                     # Saved file path target
        ]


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
