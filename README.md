# Media Processor Service

Media Processor Service is a FastAPI application that creates upload jobs, hands off transcoding to Celery workers, and stores processed media in S3-compatible object storage. The codebase is organized under app/ and uses SQLModel, Redis, PostgreSQL, boto3, and FFmpeg.

## System Flow

1. A client calls POST /api/v1/jobs to create a job.
2. The API saves a PENDING job row, calculates the raw upload key and output prefix, and returns a presigned upload URL for the temporary bucket.
3. The client uploads the media file directly to object storage with that URL.
4. The client calls POST /api/v1/jobs/{job_id}/start.
5. The API marks the job QUEUED, downloads the uploaded file into /tmp, and dispatches the Celery task.
6. The worker loads the job and media profile, marks the job PROCESSING, validates the input with ffprobe, runs FFmpeg, uploads the generated artifacts, and marks the job FINISHED.
7. If processing fails, the worker marks the job FAILED and stores the error message.

The FastAPI docs are available at /api/docs and /api/redoc.

## Project Layout

```text
app/
├── core/
│   ├── config.py
│   ├── database.py
│   ├── logger_config.py
│   └── s3.py
├── models/
│   ├── job.py
│   ├── media_profile.py
│   └── video_quality.py
├── routes/
│   └── v1/
│       ├── jobs.py
│       ├── media_profiles.py
│       └── video_qualities.py
├── services/
│   ├── ffmpeg_service.py
│   ├── job_service.py
│   ├── media_profile_service.py
│   ├── storage_service.py
│   └── video_quality_service.py
├── tests/
│   ├── api/
│   ├── integration/
│   └── worker/
└── worker/
    ├── celery_app.py
    └── tasks.py
```

## Job States

The job status enum is PENDING, QUEUED, PROCESSING, FINISHED, and FAILED.

* PENDING: the job exists and the presigned upload URL has been issued.
* QUEUED: the upload has been accepted and the worker task has been queued.
* PROCESSING: the Celery worker is transcoding the input.
* FINISHED: the output files have been written to the processed bucket.
* FAILED: processing stopped and the error column was updated.

The job row stores s3_input_key and s3_output_prefix when the job is created. The worker updates status and error while processing; those path fields are not recalculated later.

## Media Processing Behavior

The worker first validates the uploaded file with ffprobe. It parses ffprobe JSON output and requires at least one stream whose codec_type is video.

If validation passes, the worker creates a temporary output directory, determines whether the source has audio or subtitles, and then runs FFmpeg once per compatible video quality from the selected media profile. Each run produces DASH output with HLS playlist generation enabled, plus a cover image. The generated files are uploaded to the processed bucket, and the original uploaded file is also copied there.

Cleanup happens in a finally block. The code removes the downloaded temporary file and then attempts to remove the temporary output path.

## Testing

Pytest coverage is split across app/tests/api/, app/tests/worker/, and app/tests/integration/.

* API tests use the shared client and db_session fixtures from app/tests/conftest.py and mock Celery and S3 interactions.
* Worker tests patch subprocess.run so ffprobe and ffmpeg calls can be controlled without invoking real binaries.
* Integration tests exercise the real FFmpeg pipeline against sample media assets.

The pytest configuration lives in app/pytest.ini.
