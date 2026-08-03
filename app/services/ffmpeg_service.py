import os
import json
import logging
import tempfile
import subprocess

from core.config import settings
from models.job import Job
from models.media_profile import MediaProfile
from services.storage_service import create_bucket, get_file_from_bucket, save_file_to_bucket_with_path

logger = logging.getLogger("ffmpeg.service")


def validate_uploaded_video_file(local_file_path: str) -> bool:
    """Uses ffprobe to deeply inspect the file structure and verify a valid video stream exists."""
    ffprobe_cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "stream=codec_type",
        "-of", "json",
        local_file_path
    ]
    try:
        result = subprocess.run(ffprobe_cmd, capture_output=True, text=True, check=True)
        metadata = json.loads(result.stdout)
        
        streams = metadata.get("streams", [])
        return any(stream.get("codec_type") == "video" for stream in streams)
    except (subprocess.CalledProcessError, json.JSONDecodeError, KeyError):
        return False



def _has_subtitle(input_path: str) -> bool:
    """Check if input file has a subtitle stream."""
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "s:0", "-show_entries",
             "stream=codec_type", "-of", "default=noprint_wrappers=1:nokey=1:noescaping=1",
             input_path],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0 and "subtitle" in result.stdout
    except Exception as e:
        logger.warning(f"Could not detect subtitle stream: {e}")
        return False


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


def _get_video_quality(input_path: str) -> dict[str, str] | None:
    """Determines the video quality"""
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                "stream=codec_name,profile,width,height,bit_rate", "-of", "default=noprint_wrappers=1", input_path],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
        data: dict[str, str] = {}
        for line in result.stdout.splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                data[k.strip()] = v.strip()

        if "width" not in data or "height" not in data:
            return None

        return data

    except Exception as e:
        logger.warning(f"Could not determine the video quality: {e}")
        return None


def _filter_qualities_by_source(qualities: list[dict], source_w: int, source_h: int) -> list[dict]:
    allowed = []
    for q in qualities:
        target_w, target_h = map(int, q['scale_res'].split(":"))
        if target_w <= source_w and target_h <= source_h:
            allowed.append(q)

    return allowed


def _format_cover_timestamp(seconds: int) -> str:
    """Convert seconds into ffmpeg timestamp format."""
    hours, remainder = divmod(max(0, seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.000"


def process_video(
    job: Job,
    media_profile: MediaProfile,
):
    temporary_bucket = settings.TEMPORARY_BUCKET
    processed_bucket = settings.PROCESSED_BUCKET
    create_bucket(processed_bucket)

    vid_path = get_file_from_bucket(
        bucket=temporary_bucket, local_destination_path=tempfile.NamedTemporaryFile(
            delete=False).name, s3_key=job.s3_input_key
    )
    if not vid_path:
        logger.warning(f"Couldn't find the video in s3.", extra={
                "video_path": vid_path,
                "job": job.model_dump(),
        })
        raise Exception

    logger.info("Executing video integrity validation check.")
    if not validate_uploaded_video_file(vid_path):
        raise ValueError("Security violation or invalid media: Uploaded file contains no valid video stream.")
        
    # --- Proceed to heavy FFmpeg rendering rules after passing validation ---
    logger.info("Validation passed. Initializing single-pass fMP4 rendering engine.")
    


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

    out_dir = tempfile.mkdtemp()
    has_audio = _has_audio_stream(vid_path)

    source_data = _get_video_quality(vid_path)

    if not source_data:
        raise ValueError("Failed to fetch the quality from video")

    qualities = _filter_qualities_by_source(qualities, source_w=int(
        source_data["width"]), source_h=int(source_data["height"]))

    try:
        for quality in qualities:
            logger.info(f"Encoding {quality['quality_name']}...")

            # Base initialization with input file
            cmd_video = [
                "ffmpeg",
                "-i", vid_path,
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
                # Handy: Caps spike bitrates to match target
                "-maxrate", quality['image_bit_rate'],
                # Handy: VBV buffer control
                "-bufsize", str(
                    int(quality['image_bit_rate'].replace('k', '')) * 2) + 'k'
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
                # Kept from your list: Sets HLS playlist type to VOD
                "-hls_playlist_type", "vod",
                "-hls_master_name", "master.m3u8",  # Kept from your list: Name of the HLS index
                "manifest.mpd"                      # Final output file target
            ])

            subprocess.run(cmd_video, check=True, cwd=out_dir)

        # SUBTITLES
        if _has_subtitle(vid_path):
            with tempfile.NamedTemporaryFile(delete=False, suffix=".srt") as srt_tmp:
                subtitle_input_path = srt_tmp.name
                subprocess.run(
                    ["ffmpeg", "-i", vid_path, "-map",
                        "0:s:0", subtitle_input_path],
                    check=True
                )

            subtitle_dir = os.path.join(out_dir, "sub")
            os.makedirs(subtitle_dir, exist_ok=True)

            cmd_subtitles = [
                "ffmpeg",
                "-f", "srt",
                "-i", subtitle_input_path,
                "-c:s", "webvtt",
                os.path.join(subtitle_dir, "subtitles.vtt"),
            ]
            subprocess.run(cmd_subtitles, check=True, cwd=out_dir)

        # COVER
        cmd_cover = [
            "ffmpeg", "-y",
            # media_profile.cover_from_video -> will return an int representing second
            "-ss", _format_cover_timestamp(media_profile.cover_from_video),
            "-i", vid_path,               # Input video
            "-frames:v", "1",               # Extract exactly one video frame
            # High-quality scale factor (1-31, lower is better quality)
            "-q:v", "2",
            # Optional: Scale image to match video dimensions
            "-vf", f"scale={qualities[0]['scale_res']}",
            "cover.jpg"                     # Saved file path target
        ]
        subprocess.run(cmd_cover, check=True, cwd=out_dir)

        final_s3_output_path = job.s3_output_prefix
        
        outputs = []
        for fn in os.listdir(out_dir):
            object_name = os.path.join(final_s3_output_path, fn)
            obj_path = os.path.join(out_dir, fn)
            save_file_to_bucket_with_path(
                bucket=processed_bucket,
                local_file_path=obj_path,
                destination_path=object_name
            )
            outputs.append(obj_path)

        # Save the original video
        file_extention = os.path.splitext(os.path.basename(job.filename))[-1]
        save_file_to_bucket_with_path(
            bucket=processed_bucket,
            local_file_path=vid_path,
            destination_path=f"{final_s3_output_path}original_{job.job_id}{file_extention}"
        )

        logger.info(f"Video processing completed successfully.", extra={})
        return outputs
    except Exception as e:
        logger.warning(f"Failed to process video: {e}", extra={})
        raise e
    finally:
        try:
            os.remove(vid_path)
            os.remove(out_dir)
        except Exception as e:
            logger.warning(f"Failed to clean up temporary files: {e}")
            pass
