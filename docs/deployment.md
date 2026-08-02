# Deployment Guide

## Services

- `backend`: FastAPI API served by Uvicorn/Gunicorn.
- `worker`: Celery worker for email, SMS, reports, and notification jobs.
- `postgres`: relational database.
- `redis`: cache and Celery broker.
- `minio`: local S3-compatible object storage.
- `frontend`: Vite React application.

## Release Checklist

1. Create production secrets and set `SECRET_KEY`, database credentials, Redis URL, and MinIO/S3 credentials.
2. Build immutable backend and frontend images.
3. Run `alembic upgrade head` once per release.
4. Run `python -m app.seed` only in staging/demo environments.
5. Serve frontend static files through a CDN or Nginx.
6. Put the API behind HTTPS and restrict CORS.
7. Configure database backups and object storage lifecycle policies.
8. Connect email/SMS providers in Celery tasks.
9. Add monitoring for `/health`, worker queue length, API errors, and database health.

## Environment Variables

See `backend/.env.example` and `frontend/.env.example`.
