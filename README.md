# RAJ PCM AI CLASSES

Full-stack LMS for an online coaching institute with FastAPI, PostgreSQL, Alembic, JWT auth, RBAC, React, TypeScript, Material UI, TanStack Query, Redux Toolkit, Redis/Celery, and MinIO-ready file storage.

## What Is Included

- Student self-registration and JWT login with refresh token generation.
- Admin-created educator, management staff, and admin accounts.
- RBAC dependencies for student, educator, staff, and admin workflows.
- Normalized database models for users, roles, permissions, profiles, courses, batches, enrollments, subjects, chapters, topics, schedules, materials, assignments, submissions, quizzes, questions, tests, attempts, attendance, notifications, announcements, discussions, comments, and audit logs.
- REST APIs with pagination/search for the core LMS modules.
- React app with public pages, registration/login, dashboards, courses, schedule, assignments, users, analytics/notifications, responsive layout, and dark mode.
- Docker Compose for PostgreSQL, Redis, MinIO, FastAPI, Celery worker, and Vite frontend.
- Alembic migration and seed data for local testing.

## Local Quick Start

```bash
cd backend
..\.venv\Scripts\python.exe -m app.seed
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

In another terminal:

```bash
cd frontend
npm.cmd install
npm.cmd run dev
```

Open:

- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs

The app is local-first by default and uses SQLite from `backend/.env`:

```text
DATABASE_URL=sqlite:///./lms_local.db
PAYMENT_PROVIDER=mock
INSTITUTE_NAME="RAJ PCM AI CLASSES"
```

The shipped configuration uses `RAJ PCM AI CLASSES`. Contact students via WhatsApp/phone at `6361198195` and email at `rajnish.amca@gmail.com`.

## Student enrollment flow

1. Visitors browse published programmes at `/courses` and open a course detail page.
2. New students create an account; existing students sign in and return to the selected programme.
3. The student selects a fee plan and is sent to the configured PhonePe checkout.
4. PhonePe callback/verification activates the enrollment. The programme then appears under **My enrolled courses** in the student LMS.

For local development, `PAYMENT_PROVIDER=mock` makes the payment-return verification button complete the same enrollment flow without a real transaction. Use real PhonePe credentials and callback URLs only in the secure deployment environment.

Seeded login password for every demo account:

```text
Password123!
```

Demo accounts:

```text
admin@rajcoach.in
staff@rajcoach.in
educator@rajcoach.in
student@rajcoach.in
```

## Local Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

Use SQLite locally. PostgreSQL remains supported by changing `DATABASE_URL` later.

## Local Frontend Without Docker

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

## Testing

```bash
cd backend
pytest

cd ../frontend
npm run build
```

## Production Notes

- Replace `SECRET_KEY` with a long random secret.
- Use managed PostgreSQL, Redis, object storage, and HTTPS ingress in production.
- Switch `PAYMENT_PROVIDER=phonepe` only after real PhonePe merchant credentials and callback URLs are configured.
- Keep payment access dependent on backend verification. The local mock provider marks a payment paid only through `/payments/verify`.
- Store uploaded file metadata in `materials` and object bytes in MinIO/S3.
- Run migrations as a release step: `alembic upgrade head`.
- Run Celery workers separately from the API process.
- Configure email/SMS providers behind Celery tasks for verification, password reset, and notifications.
- Add backup automation for PostgreSQL and object storage.
- Keep CORS origins restricted to deployed frontend domains.
