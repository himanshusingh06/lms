from collections.abc import Generator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_token
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import Course, CourseStatus, FeeScheme, FeeSchemeType, User, UserRole


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_db() -> Generator[Session, None, None]:
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    db = testing_session()
    try:
        yield db
    finally:
        db.close()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_published_course_shows_public_fee_plans_and_requires_payment_before_access(db_session: Session) -> None:
    course = Course(
        name="JEE PCM Accelerator",
        code="JEE-PCM-26",
        category="JEE Preparation",
        description="Live PCM preparation.",
        price=30000,
        discount=5000,
        status=CourseStatus.published,
        class_level="Class 12",
    )
    draft = Course(name="Hidden draft", code="DRAFT-26", category="Internal", price=1, status=CourseStatus.draft)
    student = User(full_name="Enrollment Student", email="student@example.com", mobile_number="6361198195", hashed_password="not-used", role=UserRole.student)
    db_session.add_all([course, draft, student])
    db_session.flush()
    db_session.add(FeeScheme(course_id=course.id, name="One time", scheme_type=FeeSchemeType.one_time, total_amount=25000, access_days_per_payment=180))
    db_session.commit()

    client = TestClient(app)
    detail = client.get(f"/api/v1/public/courses/{course.id}")
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["course"]["name"] == "JEE PCM Accelerator"
    assert payload["fee_schemes"][0]["total_amount"] == 25000
    assert len(payload["learning_outcomes"]) == 3
    assert client.get(f"/api/v1/public/courses/{draft.id}").status_code == 404

    token = create_token(str(student.id), expires_delta=timedelta(minutes=10), token_type="access")
    enrollment = client.post(f"/api/v1/enrollments?course_id={course.id}", headers={"Authorization": f"Bearer {token}"})
    assert enrollment.status_code == 201
    assert enrollment.json()["status"] == "payment_required"
