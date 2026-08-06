from datetime import date, timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.sql import false
from sqlalchemy.orm import Session

from app.api.deps import educator_staff_admin, get_current_user, staff_or_admin
from app.core.config import settings
from app.db.session import get_db
from app.models import (
    Announcement,
    Assignment,
    Attendance,
    Course,
    CourseEducator,
    CourseStatus,
    Discussion,
    Enrollment,
    FeeScheme,
    Material,
    Notification,
    PaymentOrder,
    PaymentStatus,
    Quiz,
    Schedule,
    Submission,
    Test,
    TestAttempt,
    User,
    UserRole,
)
from app.schemas.common import (
    AnnouncementRead,
    AttendanceIn,
    AttendanceBulkIn,
    AssignmentIn,
    AssignmentRead,
    AttendanceRead,
    CourseIn,
    CourseRead,
    DashboardRead,
    DiscussionIn,
    DiscussionRead,
    EnrollmentAccessIn,
    EnrollmentBlockIn,
    EnrollmentRead,
    FeeSchemeIn,
    FeeSchemeRead,
FeeSchemeUpdate,
    MaterialIn,
    MaterialRead,
    NotificationIn,
    NotificationRead,
    Page,
    PaymentRead,
    PaymentStartIn,
    PaymentVerifyIn,
    QuizIn,
    QuizRead,
    ScheduleIn,
    ScheduleRead,
    SearchResults,
    SubmissionIn,
    SubmissionGradeIn,
    GradebookIn,
    SubmissionRead,
    StudentProfileRead,
    TestIn,
    TestRead,
    UserDetailRead,
    UserRead,
    PublicCourseDetail,
)
from app.services.payments import apply_verified_payment, create_payment_order, mark_overdue_orders, verify_payment

router = APIRouter(tags=["LMS Resources"])


def _accessible_course_ids(db: Session, current_user: User) -> list[Any]:
    if current_user.role == UserRole.student:
        return enrolled_course_ids(db, current_user)
    if current_user.role == UserRole.educator:
        primary = db.scalars(select(Course.id).where(Course.educator_id == current_user.id)).all()
        assigned = db.scalars(select(CourseEducator.course_id).where(CourseEducator.educator_id == current_user.id)).all()
        return list(set(primary) | set(assigned))
    return []


def _require_course_access(db: Session, current_user: User, course_id: Any) -> Course:
    try:
        normalized_course_id = UUID(str(course_id))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(status_code=404, detail="Course not found") from None
    course = db.get(Course, normalized_course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if current_user.role == UserRole.educator and course.id not in _accessible_course_ids(db, current_user):
        raise HTTPException(status_code=403, detail="You can only manage your own courses")
    return course


@router.get("/system/config")
def system_config() -> dict[str, str]:
    return {"institute_name": settings.institute_name, "app_name": settings.app_name, "payment_provider": settings.payment_provider}


@router.get("/public/courses", response_model=Page[CourseRead])
def public_courses(
    search: str | None = None,
    limit: int = Query(20, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
) -> Page[CourseRead]:
    stmt = select(Course).where(Course.status == CourseStatus.published)
    if search:
        stmt = stmt.where(or_(Course.name.ilike(f"%{search}%"), Course.code.ilike(f"%{search}%"), Course.category.ilike(f"%{search}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(Course.created_at.desc()).limit(limit).offset(offset)).all()
    return Page[CourseRead](items=items, total=total, limit=limit, offset=offset)


@router.get("/public/courses/{course_id}", response_model=PublicCourseDetail)
def public_course_detail(course_id: str, db: Session = Depends(get_db)) -> PublicCourseDetail:
    """Expose a published course and its active plans without exposing LMS content."""
    try:
        normalized_course_id = UUID(course_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Course not found") from None
    course = db.get(Course, normalized_course_id)
    if not course or course.status != CourseStatus.published:
        raise HTTPException(status_code=404, detail="Course not found")
    schemes = db.scalars(
        select(FeeScheme)
        .where(FeeScheme.course_id == course.id, FeeScheme.is_active.is_(True))
        .order_by(FeeScheme.total_amount.asc())
    ).all()
    outcomes = [
        "Live, interactive PCM classes with doubt support",
        "Concept notes, practice sheets, and recorded revision access",
        "Regular tests with a clear progress view for every learner",
    ]
    return PublicCourseDetail(
        course=CourseRead.model_validate(course),
        fee_schemes=[FeeSchemeRead.model_validate(scheme) for scheme in schemes],
        learning_outcomes=outcomes,
        live_classes_per_week=5,
    )


def paginate_query(db: Session, model: type, search: str | None, limit: int, offset: int) -> Page[Any]:
    stmt = select(model)
    if search:
        filters = []
        for column in model.__table__.columns:
            if isinstance(column.type, String):
                filters.append(cast(column, String).ilike(f"%{search}%"))
        if filters:
            stmt = stmt.where(or_(*filters))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(model.created_at.desc()).limit(limit).offset(offset)).all()
    return Page(items=items, total=total, limit=limit, offset=offset)


def create_record(db: Session, model: type, payload: Any, extra: dict[str, Any] | None = None) -> Any:
    data = payload.model_dump()
    if extra:
        data.update(extra)
    record = model(**data)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def ensure_due_notifications(db: Session, user: User) -> None:
    if user.role != UserRole.student:
        return
    horizon = date.today() + timedelta(days=5)
    due_orders = db.scalars(select(PaymentOrder).where(PaymentOrder.student_id == user.id, PaymentOrder.status == PaymentStatus.pending, PaymentOrder.due_date <= horizon)).all()
    changed = False
    for order in due_orders:
        title = f"EMI due on {order.due_date.strftime('%d %b')}"
        exists = db.scalar(select(Notification).where(Notification.user_id == user.id, Notification.title == title))
        if not exists:
            db.add(Notification(user_id=user.id, title=title, body=f"Your course fee of ₹{order.amount} is due soon. Pay early to keep uninterrupted access.", channel="in_app"))
            changed = True
    if changed:
        db.commit()


def enrolled_course_ids(db: Session, user: User) -> list[Any]:
    if user.role != UserRole.student:
        return []
    return db.scalars(select(Enrollment.course_id).where(Enrollment.student_id == user.id, Enrollment.is_active.is_(True))).all()


def restrict_to_student_courses(stmt: Any, db: Session, current_user: User, course_column: Any) -> Any:
    if current_user.role != UserRole.student:
        return stmt
    course_ids = enrolled_course_ids(db, current_user)
    return stmt.where(course_column.in_(course_ids) if course_ids else false())


@router.get("/users", response_model=Page[UserRead])
def list_users(
    role: UserRole | None = None,
    search: str | None = None,
    limit: int = Query(20, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    _: User = Depends(staff_or_admin),
) -> Page[UserRead]:
    stmt = select(User)
    if role:
        stmt = stmt.where(User.role == role)
    if search:
        stmt = stmt.where(or_(User.full_name.ilike(f"%{search}%"), User.email.ilike(f"%{search}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    return Page[UserRead](items=db.scalars(stmt.limit(limit).offset(offset)).all(), total=total, limit=limit, offset=offset)


@router.get("/users/{user_id}/detail")
def user_detail(user_id: str, db: Session = Depends(get_db), _: User = Depends(staff_or_admin)) -> dict[str, Any]:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    enrollments = db.scalars(select(Enrollment).where(Enrollment.student_id == user.id)).all()
    course_ids = [item.course_id for item in enrollments]
    courses = db.scalars(select(Course).where(Course.id.in_(course_ids) if course_ids else false())).all()
    payments = db.scalars(select(PaymentOrder).where(PaymentOrder.student_id == user.id).order_by(PaymentOrder.due_date.asc())).all()
    attendance = db.scalars(select(Attendance).where(Attendance.student_id == user.id)).all()
    course_map = {course.id: course for course in courses}
    enrolled = []
    for enrollment in enrollments:
        course = course_map.get(enrollment.course_id)
        if not course:
            continue
        scheme = db.get(FeeScheme, enrollment.fee_scheme_id) if enrollment.fee_scheme_id else None
        enrolled.append({
            "enrollment": EnrollmentRead.model_validate(enrollment),
            "course": CourseRead.model_validate(course),
            "fee_scheme": FeeSchemeRead.model_validate(scheme) if scheme else None,
        })
    return {
        "user": UserDetailRead.model_validate(user),
        "student_profile": StudentProfileRead.model_validate(user.student_profile) if user.student_profile else None,
        "enrolled_courses": enrolled,
        "payments": [PaymentRead.model_validate(item) for item in payments],
        "analytics": {
            "enrolled_courses": len(courses),
            "attendance_percent": round(sum(1 for item in attendance if item.status == "present") / len(attendance) * 100, 2) if attendance else 0,
            "paid_amount": sum(float(item.amount) for item in payments if item.status in {PaymentStatus.paid, PaymentStatus.late_paid}),
            "pending_dues": sum(1 for item in payments if item.status in {PaymentStatus.pending, PaymentStatus.overdue}),
        },
    }


@router.put("/users/{user_id}/enrollments/{course_id}/access", response_model=EnrollmentRead)
def set_enrollment_access(user_id: str, course_id: str, payload: EnrollmentAccessIn, db: Session = Depends(get_db), current_user: User = Depends(staff_or_admin)) -> Enrollment:
    """Admin grants/updates a student's course access with a chosen subscription plan."""
    course = _require_course_access(db, current_user, course_id)
    student = db.get(User, user_id)
    if not student or student.role != UserRole.student:
        raise HTTPException(status_code=404, detail="Student not found")
    enrollment = db.scalar(select(Enrollment).where(Enrollment.student_id == student.id, Enrollment.course_id == course.id))
    if not enrollment:
        enrollment = Enrollment(student_id=student.id, course_id=course.id)
        db.add(enrollment)
        db.flush()
    if payload.fee_scheme_id:
        scheme = db.get(FeeScheme, payload.fee_scheme_id)
        if not scheme or scheme.course_id != course.id:
            raise HTTPException(status_code=404, detail="Fee scheme not found for this course")
        enrollment.fee_scheme_id = scheme.id
        if scheme.scheme_type.value == "one_time":
            enrollment.access_until = date.today() + timedelta(days=max(payload.access_days or 3650, 3650))
        elif payload.access_days:
            base = max(date.today(), enrollment.access_until or date.today())
            enrollment.access_until = base + timedelta(days=payload.access_days)
    if payload.access_until:
        enrollment.access_until = payload.access_until
    enrollment.is_active = payload.is_active
    enrollment.payment_state = "active" if payload.is_active else "blocked"
    if payload.is_active:
        enrollment.blocked_reason = None
        enrollment.blocked_at = None
    db.commit()
    db.refresh(enrollment)
    return enrollment


@router.put("/users/{user_id}/enrollments/{course_id}/block", response_model=EnrollmentRead)
def block_enrollment_access(user_id: str, course_id: str, payload: EnrollmentBlockIn, db: Session = Depends(get_db), current_user: User = Depends(staff_or_admin)) -> Enrollment:
    """Admin blocks a specific course for a student with a reason message."""
    course = _require_course_access(db, current_user, course_id)
    student = db.get(User, user_id)
    if not student or student.role != UserRole.student:
        raise HTTPException(status_code=404, detail="Student not found")
    enrollment = db.scalar(select(Enrollment).where(Enrollment.student_id == student.id, Enrollment.course_id == course.id))
    if not enrollment:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    enrollment.is_active = payload.is_active
    enrollment.payment_state = "blocked"
    enrollment.blocked_reason = payload.reason
    from datetime import datetime as _dt
    enrollment.blocked_at = _dt.utcnow()
    db.commit()
    db.refresh(enrollment)
    return enrollment


@router.get("/courses", response_model=Page[CourseRead])
def list_courses(
    search: str | None = None,
    limit: int = Query(20, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Page[CourseRead]:
    stmt = select(Course)
    if current_user.role == UserRole.student:
        enrolled_ids = enrolled_course_ids(db, current_user)
        stmt = stmt.where(Course.id.in_(enrolled_ids) if enrolled_ids else false())
    elif current_user.role == UserRole.educator:
        accessible = _accessible_course_ids(db, current_user)
        stmt = stmt.where(Course.id.in_(accessible) if accessible else false())
    if search:
        stmt = stmt.where(or_(Course.name.ilike(f"%{search}%"), Course.code.ilike(f"%{search}%"), Course.category.ilike(f"%{search}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(Course.created_at.desc()).limit(limit).offset(offset)).all()
    return Page[CourseRead](items=items, total=total, limit=limit, offset=offset)


@router.get("/courses/{course_id}/workspace")
def course_workspace(course_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> dict[str, Any]:
    course = _require_course_access(db, current_user, course_id)
    if current_user.role == UserRole.student and course.id not in enrolled_course_ids(db, current_user):
        raise HTTPException(status_code=403, detail="You are not enrolled in this course")
    enrollments = db.scalars(select(Enrollment).where(Enrollment.course_id == course.id)).all()
    student_ids = [item.student_id for item in enrollments]
    students = db.scalars(select(User).where(User.id.in_(student_ids) if student_ids else false(), User.role == UserRole.student)).all()
    educator_ids = set(db.scalars(select(CourseEducator.educator_id).where(CourseEducator.course_id == course.id)).all())
    if course.educator_id:
        educator_ids.add(course.educator_id)
    educators = db.scalars(select(User).where(User.id.in_(educator_ids) if educator_ids else false(), User.role == UserRole.educator)).all()
    schedules = db.scalars(select(Schedule).where(Schedule.course_id == course.id).order_by(Schedule.scheduled_date.asc())).all()
    assignments = db.scalars(select(Assignment).where(Assignment.course_id == course.id).order_by(Assignment.created_at.desc())).all()
    tests = db.scalars(select(Test).where(Test.course_id == course.id).order_by(Test.created_at.desc())).all()
    attendance = db.scalars(select(Attendance).where(Attendance.student_id.in_(student_ids) if student_ids else false())).all()
    payments = db.scalars(select(PaymentOrder).where(PaymentOrder.course_id == course.id).order_by(PaymentOrder.due_date.asc())).all()
    present = sum(1 for row in attendance if row.status == "present")
    return {
        "course": CourseRead.model_validate(course),
        "students": [UserRead.model_validate(item) for item in students],
        "educators": [UserRead.model_validate(item) for item in educators],
        "schedules": [ScheduleRead.model_validate(item) for item in schedules],
        "assignments": [AssignmentRead.model_validate(item) for item in assignments],
        "tests": [TestRead.model_validate(item) for item in tests],
        "analytics": {
            "students": len(students),
            "classes": len(schedules),
            "assignments": len(assignments),
            "tests": len(tests),
            "attendance_percent": round((present / len(attendance)) * 100, 2) if attendance else 0,
            "pending_payments": sum(1 for item in payments if item.status in {PaymentStatus.pending, PaymentStatus.overdue}),
        },
    }


@router.post("/courses", response_model=CourseRead, status_code=201)
def create_course(
    payload: CourseIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(educator_staff_admin),
) -> Course:
    data = payload.model_dump()
    if current_user.role == UserRole.educator:
        data["educator_id"] = current_user.id
        if data.get("status") == CourseStatus.archived:
            data["status"] = CourseStatus.draft
    record = Course(**data)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.put("/courses/{course_id}", response_model=CourseRead)
def update_course(
    course_id: str,
    payload: CourseIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(educator_staff_admin),
) -> Course:
    course = _require_course_access(db, current_user, course_id)
    for key, value in payload.model_dump().items():
        setattr(course, key, value)
    if current_user.role == UserRole.educator:
        course.educator_id = current_user.id
    db.commit()
    db.refresh(course)
    return course


@router.delete("/courses/{course_id}", status_code=204)
def delete_course(course_id: str, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> None:
    course = _require_course_access(db, current_user, course_id)
    db.delete(course)
    db.commit()


@router.get("/courses/{course_id}/detail")
def course_edit_detail(course_id: str, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> dict[str, Any]:
    """Admin/staff view of a course plus its fee schemes for editing."""
    course = _require_course_access(db, current_user, course_id)
    schemes = db.scalars(select(FeeScheme).where(FeeScheme.course_id == course.id).order_by(FeeScheme.total_amount.asc())).all()
    return {
        "course": CourseRead.model_validate(course),
        "fee_schemes": [FeeSchemeRead.model_validate(scheme) for scheme in schemes],
    }


@router.put("/fee-schemes/{scheme_id}", response_model=FeeSchemeRead)
def update_fee_scheme(scheme_id: str, payload: FeeSchemeUpdate, db: Session = Depends(get_db), current_user: User = Depends(staff_or_admin)) -> FeeScheme:
    scheme = db.get(FeeScheme, scheme_id)
    if not scheme:
        raise HTTPException(status_code=404, detail="Fee scheme not found")
    _require_course_access(db, current_user, scheme.course_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(scheme, key, value)
    db.commit()
    db.refresh(scheme)
    return scheme


@router.delete("/fee-schemes/{scheme_id}", status_code=204)
def delete_fee_scheme(scheme_id: str, db: Session = Depends(get_db), current_user: User = Depends(staff_or_admin)) -> None:
    scheme = db.get(FeeScheme, scheme_id)
    if not scheme:
        raise HTTPException(status_code=404, detail="Fee scheme not found")
    _require_course_access(db, current_user, scheme.course_id)
    db.delete(scheme)
    db.commit()


@router.get("/fee-schemes", response_model=Page[FeeSchemeRead])
def list_fee_schemes(
    course_id: str | None = None,
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Page[FeeSchemeRead]:
    stmt = select(FeeScheme).where(FeeScheme.is_active.is_(True))
    if course_id:
        stmt = stmt.where(FeeScheme.course_id == course_id)
    if current_user.role == UserRole.educator:
        stmt = stmt.join(Course, FeeScheme.course_id == Course.id).where(Course.educator_id == current_user.id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    return Page[FeeSchemeRead](items=db.scalars(stmt.limit(limit).offset(offset)).all(), total=total, limit=limit, offset=offset)


@router.post("/fee-schemes", response_model=FeeSchemeRead, status_code=201)
def create_fee_scheme(payload: FeeSchemeIn, db: Session = Depends(get_db), _: User = Depends(staff_or_admin)) -> FeeScheme:
    if not db.get(Course, payload.course_id):
        raise HTTPException(status_code=404, detail="Course not found")
    return create_record(db, FeeScheme, payload)


@router.post("/enrollments", status_code=201)
def enroll(course_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> dict[str, str]:
    """Keep the legacy endpoint useful while enforcing the paid enrollment flow."""
    if current_user.role != UserRole.student:
        raise HTTPException(status_code=403, detail="Only students can enroll in a course")
    course = _require_course_access(db, current_user, course_id)
    if course.status != CourseStatus.published:
        raise HTTPException(status_code=404, detail="Course is not available for enrollment")
    enrollment = db.scalar(select(Enrollment).where(Enrollment.student_id == current_user.id, Enrollment.course_id == course.id))
    if enrollment and enrollment.is_active:
        return {"status": "already_enrolled"}
    return {"status": "payment_required"}


@router.post("/courses/{course_id}/enrollments", status_code=201)
def add_enrollment(course_id: str, student_id: str, db: Session = Depends(get_db), current_user: User = Depends(staff_or_admin)) -> dict[str, str]:
    course = _require_course_access(db, current_user, course_id)
    student = db.get(User, student_id)
    if not student or student.role != UserRole.student:
        raise HTTPException(status_code=404, detail="Student not found")
    existing = db.scalar(select(Enrollment).where(Enrollment.student_id == student.id, Enrollment.course_id == course.id))
    if existing:
        return {"status": "already_enrolled"}
    db.add(Enrollment(student_id=student.id, course_id=course.id))
    db.commit()
    return {"status": "enrolled"}


@router.get("/courses/{course_id}/enrollments", response_model=Page[UserRead])
def course_enrollments(course_id: str, limit: int = Query(50, le=100), offset: int = 0, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> Page[UserRead]:
    _require_course_access(db, current_user, course_id)
    stmt = select(User).join(Enrollment, Enrollment.student_id == User.id).where(Enrollment.course_id == course_id, User.role == UserRole.student)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    return Page[UserRead](items=db.scalars(stmt.order_by(User.full_name).limit(limit).offset(offset)).all(), total=total, limit=limit, offset=offset)


@router.get("/courses/{course_id}/educators", response_model=Page[UserRead])
def course_educators(course_id: str, limit: int = Query(50, le=100), offset: int = 0, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> Page[UserRead]:
    course = _require_course_access(db, current_user, course_id)
    ids = set(db.scalars(select(CourseEducator.educator_id).where(CourseEducator.course_id == course.id)).all())
    if course.educator_id:
        ids.add(course.educator_id)
    stmt = select(User).where(User.id.in_(ids) if ids else false(), User.role == UserRole.educator)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    return Page[UserRead](items=db.scalars(stmt.order_by(User.full_name).limit(limit).offset(offset)).all(), total=total, limit=limit, offset=offset)


@router.post("/courses/{course_id}/educators", status_code=201)
def assign_course_educator(course_id: str, educator_id: str, db: Session = Depends(get_db), current_user: User = Depends(staff_or_admin)) -> dict[str, str]:
    course = _require_course_access(db, current_user, course_id)
    educator = db.get(User, educator_id)
    if not educator or educator.role != UserRole.educator:
        raise HTTPException(status_code=404, detail="Educator not found")
    exists = db.scalar(select(CourseEducator).where(CourseEducator.course_id == course.id, CourseEducator.educator_id == educator.id))
    if not exists and course.educator_id != educator.id:
        db.add(CourseEducator(course_id=course.id, educator_id=educator.id))
        db.commit()
    return {"status": "assigned"}


@router.delete("/courses/{course_id}/educators/{educator_id}", status_code=204)
def remove_course_educator(course_id: str, educator_id: str, db: Session = Depends(get_db), current_user: User = Depends(staff_or_admin)) -> None:
    course = _require_course_access(db, current_user, course_id)
    if course.educator_id == UUID(educator_id):
        course.educator_id = None
    assigned = db.scalar(select(CourseEducator).where(CourseEducator.course_id == course.id, CourseEducator.educator_id == educator_id))
    if assigned:
        db.delete(assigned)
    db.commit()


@router.get("/payments", response_model=Page[PaymentRead])
def list_payments(limit: int = Query(50, le=100), offset: int = 0, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> Page[PaymentRead]:
    mark_overdue_orders(db)
    stmt = select(PaymentOrder)
    if current_user.role == UserRole.student:
        stmt = stmt.where(PaymentOrder.student_id == current_user.id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    return Page[PaymentRead](items=db.scalars(stmt.order_by(PaymentOrder.due_date.asc()).limit(limit).offset(offset)).all(), total=total, limit=limit, offset=offset)


@router.post("/payments/start", response_model=PaymentRead, status_code=201)
def start_payment(payload: PaymentStartIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> PaymentOrder:
    if current_user.role != UserRole.student:
        raise HTTPException(status_code=403, detail="Only students can make course payments")
    scheme = db.get(FeeScheme, payload.fee_scheme_id)
    if not scheme or scheme.course_id != payload.course_id or not scheme.is_active:
        raise HTTPException(status_code=404, detail="Fee scheme not found for this course")
    course = db.get(Course, payload.course_id)
    if not course or course.status != CourseStatus.published:
        raise HTTPException(status_code=404, detail="Course is not available for enrollment")
    if payload.installment_number > scheme.installment_count:
        raise HTTPException(status_code=400, detail="Installment number exceeds the selected fee plan")
    existing = db.scalar(
        select(PaymentOrder).where(
            PaymentOrder.student_id == current_user.id,
            PaymentOrder.fee_scheme_id == scheme.id,
            PaymentOrder.installment_number == payload.installment_number,
            PaymentOrder.status.in_([PaymentStatus.pending, PaymentStatus.overdue]),
        )
    )
    if existing:
        return existing
    return create_payment_order(db, current_user, scheme, payload.installment_number)


@router.post("/payments/verify", response_model=PaymentRead)
def verify_course_payment(payload: PaymentVerifyIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> PaymentOrder:
    order = db.get(PaymentOrder, payload.order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Payment order not found")
    if current_user.role == UserRole.student and order.student_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot verify another student's payment")
    status = verify_payment(order)
    return apply_verified_payment(db, order, status)


@router.post("/payments/phonepe/callback")
def phonepe_callback(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, str]:
    provider_order_id = payload.get("merchantOrderId") or payload.get("merchantTransactionId") or payload.get("orderId")
    order = db.scalar(select(PaymentOrder).where(PaymentOrder.provider_order_id == provider_order_id))
    if not order:
        raise HTTPException(status_code=404, detail="Payment order not found")
    status = verify_payment(order)
    apply_verified_payment(db, order, status)
    return {"status": "processed"}


@router.get("/schedules", response_model=Page[ScheduleRead])
def list_schedules(
    search: str | None = None,
    course_id: str | None = None,
    limit: int = Query(20, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Page[ScheduleRead]:
    stmt = select(Schedule)
    stmt = restrict_to_student_courses(stmt, db, current_user, Schedule.course_id)
    if current_user.role == UserRole.educator:
        accessible = _accessible_course_ids(db, current_user)
        stmt = stmt.where(Schedule.course_id.in_(accessible) if accessible else false())
    if course_id:
        stmt = stmt.where(Schedule.course_id == course_id)
    if search:
        stmt = stmt.where(or_(Schedule.topic.ilike(f"%{search}%"), Schedule.day.ilike(f"%{search}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(Schedule.scheduled_date.asc()).limit(limit).offset(offset)).all()
    return Page[ScheduleRead](items=items, total=total, limit=limit, offset=offset)


@router.post("/schedules", response_model=ScheduleRead, status_code=201)
def create_schedule(payload: ScheduleIn, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> Schedule:
    _require_course_access(db, current_user, payload.course_id)
    return create_record(db, Schedule, payload)


@router.put("/schedules/{schedule_id}", response_model=ScheduleRead)
def update_schedule(schedule_id: str, payload: ScheduleIn, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> Schedule:
    schedule = db.get(Schedule, schedule_id)
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    _require_course_access(db, current_user, payload.course_id)
    for key, value in payload.model_dump().items():
        setattr(schedule, key, value)
    db.commit()
    db.refresh(schedule)
    return schedule


@router.delete("/schedules/{schedule_id}", status_code=204)
def delete_schedule(schedule_id: str, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> None:
    schedule = db.get(Schedule, schedule_id)
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    _require_course_access(db, current_user, schedule.course_id)
    db.delete(schedule)
    db.commit()


@router.get("/materials", response_model=Page[MaterialRead])
def list_materials(
    search: str | None = None,
    limit: int = Query(20, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Page[MaterialRead]:
    stmt = restrict_to_student_courses(select(Material), db, current_user, Material.course_id)
    if current_user.role == UserRole.educator:
        accessible = _accessible_course_ids(db, current_user)
        stmt = stmt.where(Material.course_id.in_(accessible) if accessible else false())
    if search:
        stmt = stmt.where(or_(Material.title.ilike(f"%{search}%"), Material.file_type.ilike(f"%{search}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(Material.created_at.desc()).limit(limit).offset(offset)).all()
    return Page[MaterialRead](items=items, total=total, limit=limit, offset=offset)


@router.post("/materials", response_model=MaterialRead, status_code=201)
def create_material(payload: MaterialIn, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> Material:
    _require_course_access(db, current_user, payload.course_id)
    return create_record(db, Material, payload, {"uploaded_by_id": current_user.id})


@router.get("/assignments", response_model=Page[AssignmentRead])
def list_assignments(
    search: str | None = None,
    limit: int = Query(20, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Page[AssignmentRead]:
    stmt = restrict_to_student_courses(select(Assignment), db, current_user, Assignment.course_id)
    if current_user.role == UserRole.educator:
        accessible = _accessible_course_ids(db, current_user)
        stmt = stmt.where(Assignment.course_id.in_(accessible) if accessible else false())
    if search:
        stmt = stmt.where(or_(Assignment.title.ilike(f"%{search}%"), Assignment.description.ilike(f"%{search}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(Assignment.created_at.desc()).limit(limit).offset(offset)).all()
    return Page[AssignmentRead](items=items, total=total, limit=limit, offset=offset)


@router.post("/assignments", response_model=AssignmentRead, status_code=201)
def create_assignment(payload: AssignmentIn, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> Assignment:
    _require_course_access(db, current_user, payload.course_id)
    return create_record(db, Assignment, payload)


@router.put("/assignments/{assignment_id}", response_model=AssignmentRead)
def update_assignment(assignment_id: str, payload: AssignmentIn, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> Assignment:
    assignment = db.get(Assignment, assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    _require_course_access(db, current_user, payload.course_id)
    for key, value in payload.model_dump().items():
        setattr(assignment, key, value)
    db.commit()
    db.refresh(assignment)
    return assignment


@router.delete("/assignments/{assignment_id}", status_code=204)
def delete_assignment(assignment_id: str, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> None:
    assignment = db.get(Assignment, assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    _require_course_access(db, current_user, assignment.course_id)
    db.delete(assignment)
    db.commit()


@router.post("/submissions", response_model=SubmissionRead, status_code=201)
def submit_assignment(payload: SubmissionIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> Submission:
    raise HTTPException(status_code=403, detail="Student submissions are collected through the assignment submission link. Students have view-only LMS access.")


@router.get("/submissions", response_model=Page[SubmissionRead])
def list_submissions(
    assignment_id: str | None = None,
    student_id: str | None = None,
    limit: int = Query(20, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Page[SubmissionRead]:
    stmt = select(Submission).join(Assignment, Submission.assignment_id == Assignment.id)
    if current_user.role == UserRole.student:
        stmt = stmt.where(Submission.student_id == current_user.id)
    elif current_user.role == UserRole.educator:
        stmt = stmt.where(Assignment.course_id.in_(_accessible_course_ids(db, current_user)))
    if assignment_id:
        stmt = stmt.where(Submission.assignment_id == assignment_id)
    if student_id and current_user.role != UserRole.student:
        stmt = stmt.where(Submission.student_id == student_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    return Page[SubmissionRead](items=db.scalars(stmt.order_by(Submission.created_at.desc()).limit(limit).offset(offset)).all(), total=total, limit=limit, offset=offset)


@router.put("/submissions/{submission_id}/grade", response_model=SubmissionRead)
def grade_submission(submission_id: str, payload: SubmissionGradeIn, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> Submission:
    submission = db.get(Submission, submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    assignment = db.get(Assignment, submission.assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    _require_course_access(db, current_user, assignment.course_id)
    if payload.grade > assignment.max_marks:
        raise HTTPException(status_code=400, detail="Grade cannot exceed maximum marks")
    submission.grade = payload.grade
    submission.feedback = payload.feedback
    submission.status = payload.status
    db.commit()
    db.refresh(submission)
    return submission


@router.get("/assignments/{assignment_id}/gradebook")
def assignment_gradebook(assignment_id: str, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> dict[str, Any]:
    assignment = db.get(Assignment, assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    _require_course_access(db, current_user, assignment.course_id)
    students = db.scalars(select(User).join(Enrollment, Enrollment.student_id == User.id).where(Enrollment.course_id == assignment.course_id, User.role == UserRole.student).order_by(User.full_name)).all()
    submissions = {row.student_id: row for row in db.scalars(select(Submission).where(Submission.assignment_id == assignment.id)).all()}
    return {"assignment": AssignmentRead.model_validate(assignment), "rows": [{"student": UserRead.model_validate(student), "submission": SubmissionRead.model_validate(submissions[student.id]) if student.id in submissions else None} for student in students]}


@router.put("/assignments/{assignment_id}/grades")
def save_assignment_grades(assignment_id: str, payload: GradebookIn, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> dict[str, Any]:
    assignment = db.get(Assignment, assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    _require_course_access(db, current_user, assignment.course_id)
    enrolled = set(db.scalars(select(Enrollment.student_id).where(Enrollment.course_id == assignment.course_id)).all())
    for record in payload.records:
        if record.student_id not in enrolled:
            raise HTTPException(status_code=400, detail="Learner is not enrolled in this course")
        if record.grade is not None and record.grade > assignment.max_marks:
            raise HTTPException(status_code=400, detail="Grade cannot exceed maximum marks")
        submission = db.scalar(select(Submission).where(Submission.assignment_id == assignment.id, Submission.student_id == record.student_id))
        if not submission:
            submission = Submission(assignment_id=assignment.id, student_id=record.student_id)
            db.add(submission)
        submission.grade, submission.feedback, submission.status = record.grade, record.feedback, record.status
    db.commit()
    return assignment_gradebook(assignment_id, db, current_user)


@router.get("/quizzes", response_model=Page[QuizRead])
def list_quizzes(
    search: str | None = None,
    limit: int = Query(20, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Page[QuizRead]:
    stmt = restrict_to_student_courses(select(Quiz), db, current_user, Quiz.course_id)
    if current_user.role == UserRole.educator:
        accessible = _accessible_course_ids(db, current_user)
        stmt = stmt.where(Quiz.course_id.in_(accessible) if accessible else false())
    if search:
        stmt = stmt.where(Quiz.title.ilike(f"%{search}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(Quiz.created_at.desc()).limit(limit).offset(offset)).all()
    return Page[QuizRead](items=items, total=total, limit=limit, offset=offset)


@router.post("/quizzes", response_model=QuizRead, status_code=201)
def create_quiz(payload: QuizIn, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> Quiz:
    _require_course_access(db, current_user, payload.course_id)
    return create_record(db, Quiz, payload)


@router.get("/tests", response_model=Page[TestRead])
def list_tests(
    search: str | None = None,
    limit: int = Query(20, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Page[TestRead]:
    stmt = restrict_to_student_courses(select(Test), db, current_user, Test.course_id)
    if current_user.role == UserRole.educator:
        accessible = _accessible_course_ids(db, current_user)
        stmt = stmt.where(Test.course_id.in_(accessible) if accessible else false())
    if search:
        stmt = stmt.where(or_(Test.title.ilike(f"%{search}%"), Test.test_type.ilike(f"%{search}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(Test.created_at.desc()).limit(limit).offset(offset)).all()
    return Page[TestRead](items=items, total=total, limit=limit, offset=offset)


@router.post("/tests", response_model=TestRead, status_code=201)
def create_test(payload: TestIn, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> Test:
    _require_course_access(db, current_user, payload.course_id)
    return create_record(db, Test, payload)


@router.get("/attendance", response_model=Page[AttendanceRead])
def list_attendance(schedule_id: str | None = None, student_id: str | None = None, limit: int = Query(20, le=100), offset: int = 0, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> Page[AttendanceRead]:
    stmt = select(Attendance).join(Schedule, Attendance.schedule_id == Schedule.id)
    if current_user.role == UserRole.student:
        enrolled_ids = enrolled_course_ids(db, current_user)
        stmt = stmt.where(Attendance.student_id == current_user.id, Schedule.course_id.in_(enrolled_ids) if enrolled_ids else false())
    if schedule_id:
        stmt = stmt.where(Attendance.schedule_id == schedule_id)
    if student_id and current_user.role != UserRole.student:
        stmt = stmt.where(Attendance.student_id == student_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(Attendance.created_at.desc()).limit(limit).offset(offset)).all()
    return Page[AttendanceRead](items=items, total=total, limit=limit, offset=offset)


@router.post("/attendance", response_model=AttendanceRead, status_code=201)
def upsert_attendance(payload: AttendanceIn, db: Session = Depends(get_db), current_user: User = Depends(staff_or_admin)) -> Attendance:
    schedule = db.get(Schedule, payload.schedule_id)
    student = db.get(User, payload.student_id)
    if not schedule or not student or student.role != UserRole.student:
        raise HTTPException(status_code=404, detail="Schedule or student not found")
    _require_course_access(db, current_user, schedule.course_id)
    if payload.student_id not in enrolled_course_ids(db, student):
        raise HTTPException(status_code=400, detail="Student is not enrolled in this course")
    attendance = db.scalar(select(Attendance).where(Attendance.schedule_id == payload.schedule_id, Attendance.student_id == payload.student_id))
    if attendance:
        attendance.status = payload.status
    else:
        attendance = Attendance(**payload.model_dump())
        db.add(attendance)
    db.commit()
    db.refresh(attendance)
    return attendance


@router.put("/attendance/{attendance_id}", response_model=AttendanceRead)
def update_attendance(attendance_id: str, payload: AttendanceIn, db: Session = Depends(get_db), current_user: User = Depends(staff_or_admin)) -> Attendance:
    attendance = db.get(Attendance, attendance_id)
    if not attendance:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    schedule = db.get(Schedule, attendance.schedule_id)
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    _require_course_access(db, current_user, schedule.course_id)
    attendance.status = payload.status
    db.commit()
    db.refresh(attendance)
    return attendance


@router.get("/schedules/{schedule_id}/attendance")
def schedule_attendance_roster(schedule_id: str, db: Session = Depends(get_db), current_user: User = Depends(educator_staff_admin)) -> dict[str, Any]:
    schedule = db.get(Schedule, schedule_id)
    if not schedule:
        raise HTTPException(status_code=404, detail="Scheduled session not found")
    _require_course_access(db, current_user, schedule.course_id)
    students = db.scalars(select(User).join(Enrollment, Enrollment.student_id == User.id).where(Enrollment.course_id == schedule.course_id, User.role == UserRole.student).order_by(User.full_name)).all()
    saved = {row.student_id: row for row in db.scalars(select(Attendance).where(Attendance.schedule_id == schedule.id)).all()}
    return {"schedule": ScheduleRead.model_validate(schedule), "rows": [{"student": UserRead.model_validate(student), "attendance": AttendanceRead.model_validate(saved[student.id]) if student.id in saved else None, "status": saved[student.id].status if student.id in saved else "present"} for student in students]}


@router.put("/schedules/{schedule_id}/attendance")
def save_schedule_attendance(schedule_id: str, payload: AttendanceBulkIn, db: Session = Depends(get_db), current_user: User = Depends(staff_or_admin)) -> dict[str, Any]:
    schedule = db.get(Schedule, schedule_id)
    if not schedule:
        raise HTTPException(status_code=404, detail="Scheduled session not found")
    _require_course_access(db, current_user, schedule.course_id)
    enrolled = set(db.scalars(select(Enrollment.student_id).where(Enrollment.course_id == schedule.course_id)).all())
    for record in payload.records:
        if record.student_id not in enrolled:
            raise HTTPException(status_code=400, detail="Learner is not enrolled in this course")
        row = db.scalar(select(Attendance).where(Attendance.schedule_id == schedule.id, Attendance.student_id == record.student_id))
        if row:
            row.status = record.status
        else:
            db.add(Attendance(schedule_id=schedule.id, student_id=record.student_id, status=record.status))
    db.commit()
    return schedule_attendance_roster(schedule_id, db, current_user)


@router.get("/notifications", response_model=Page[NotificationRead])
def list_notifications(limit: int = Query(20, le=100), offset: int = 0, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> Page[NotificationRead]:
    ensure_due_notifications(db, current_user)
    stmt = select(Notification).where(or_(Notification.user_id == current_user.id, Notification.user_id.is_(None)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    return Page[NotificationRead](items=db.scalars(stmt.limit(limit).offset(offset)).all(), total=total, limit=limit, offset=offset)


@router.post("/notifications", response_model=NotificationRead, status_code=201)
def create_notification(payload: NotificationIn, db: Session = Depends(get_db), _: User = Depends(staff_or_admin)) -> Notification:
    return create_record(db, Notification, payload)


@router.put("/notifications/{notification_id}/read", response_model=NotificationRead)
def mark_notification_read(notification_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> Notification:
    notification = db.get(Notification, notification_id)
    if not notification or notification.user_id not in {None, current_user.id}:
        raise HTTPException(status_code=404, detail="Notification not found")
    notification.is_read = True
    db.commit()
    db.refresh(notification)
    return notification


@router.get("/discussions", response_model=Page[DiscussionRead])
def list_discussions(search: str | None = None, limit: int = Query(20, le=100), offset: int = 0, db: Session = Depends(get_db)) -> Page[DiscussionRead]:
    return paginate_query(db, Discussion, search, limit, offset)


@router.post("/discussions", response_model=DiscussionRead, status_code=201)
def create_discussion(payload: DiscussionIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> Discussion:
    return create_record(db, Discussion, payload, {"author_id": current_user.id})


@router.get("/dashboard", response_model=DashboardRead)
def dashboard(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> DashboardRead:
    if current_user.role == UserRole.student:
        course_ids = enrolled_course_ids(db, current_user)
        course_filter = Course.id.in_(course_ids) if course_ids else false()
        content_filter = Assignment.course_id.in_(course_ids) if course_ids else false()
        courses = db.scalars(select(Course).where(course_filter).order_by(Course.created_at.desc()).limit(6)).all()
        assignments = db.scalars(select(Assignment).where(content_filter).order_by(Assignment.due_at.asc()).limit(6)).all()
        payments = db.scalars(
            select(PaymentOrder)
            .where(PaymentOrder.student_id == current_user.id, PaymentOrder.status.in_([PaymentStatus.pending, PaymentStatus.overdue]))
            .order_by(PaymentOrder.due_date.asc())
            .limit(6)
        ).all()
        schedules = db.scalars(select(Schedule).where(Schedule.course_id.in_(course_ids) if course_ids else false()).order_by(Schedule.scheduled_date.asc()).limit(6)).all()
        attendance_rows = db.scalars(select(Attendance).where(Attendance.student_id == current_user.id)).all()
        present = sum(1 for row in attendance_rows if row.status == "present")
        total_attendance = len(attendance_rows)
        announcements = db.scalars(
            select(Announcement)
            .where(or_(Announcement.course_id.in_(course_ids) if course_ids else false(), Announcement.course_id.is_(None)))
            .order_by(Announcement.created_at.desc())
            .limit(5)
        ).all()
        certificates = [course.name for course in courses if any(enrollment.progress_percent >= 100 for enrollment in db.scalars(select(Enrollment).where(Enrollment.student_id == current_user.id, Enrollment.course_id == course.id)).all())]
        return DashboardRead(
            role=current_user.role,
            metrics={
                "enrolled_courses": len(courses),
                "upcoming_assignments": len(assignments),
                "pending_payments": len(payments),
                "attendance_percent": round((present / total_attendance) * 100, 2) if total_attendance else 0,
                "certificates": len(certificates),
            },
            courses=courses,
            assignments=assignments,
            payments=payments,
            schedules=schedules,
            attendance_summary={"present": present, "total": total_attendance},
            announcements=announcements,
            certificates=certificates,
        )

    if current_user.role == UserRole.educator:
        educator_courses = db.scalars(select(Course).where(Course.educator_id == current_user.id)).all()
        course_ids = [course.id for course in educator_courses]
        return DashboardRead(
            role=current_user.role,
            metrics={
                "courses": len(educator_courses),
                "assignments": db.scalar(select(func.count()).select_from(Assignment).where(Assignment.course_id.in_(course_ids) if course_ids else false())) or 0,
                "classes": db.scalar(select(func.count()).select_from(Schedule).where(Schedule.course_id.in_(course_ids) if course_ids else false())) or 0,
                "submissions": db.scalar(select(func.count()).select_from(Submission).join(Assignment, Submission.assignment_id == Assignment.id).where(Assignment.course_id.in_(course_ids) if course_ids else false())) or 0,
            },
            courses=educator_courses[:6],
            assignments=db.scalars(select(Assignment).where(Assignment.course_id.in_(course_ids) if course_ids else false()).order_by(Assignment.created_at.desc()).limit(6)).all(),
            schedules=db.scalars(select(Schedule).where(Schedule.course_id.in_(course_ids) if course_ids else false()).order_by(Schedule.scheduled_date.asc()).limit(6)).all(),
        )

    return DashboardRead(
        role=current_user.role,
        metrics={
            "students": db.scalar(select(func.count()).select_from(User).where(User.role == UserRole.student)) or 0,
            "educators": db.scalar(select(func.count()).select_from(User).where(User.role == UserRole.educator)) or 0,
            "active_courses": db.scalar(select(func.count()).select_from(Course).where(Course.status == CourseStatus.published)) or 0,
            "enrollments": db.scalar(select(func.count()).select_from(Enrollment)) or 0,
            "pending_payments": db.scalar(select(func.count()).select_from(PaymentOrder).where(PaymentOrder.status.in_([PaymentStatus.pending, PaymentStatus.overdue]))) or 0,
        },
        courses=db.scalars(select(Course).order_by(Course.created_at.desc()).limit(6)).all(),
        payments=db.scalars(select(PaymentOrder).order_by(PaymentOrder.due_date.asc()).limit(6)).all(),
        schedules=db.scalars(select(Schedule).order_by(Schedule.scheduled_date.asc()).limit(6)).all(),
        announcements=db.scalars(select(Announcement).order_by(Announcement.created_at.desc()).limit(5)).all(),
    )


@router.get("/analytics/overview")
def analytics_overview(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> dict[str, Any]:
    if current_user.role == UserRole.student:
        raise HTTPException(status_code=403, detail="Student analytics are not available. Use the course dashboard for your learning status.")
    if current_user.role == UserRole.educator:
        course_ids = db.scalars(select(Course.id).where(Course.educator_id == current_user.id)).all()
        return {
            "courses": len(course_ids),
            "assignments": db.scalar(select(func.count()).select_from(Assignment).where(Assignment.course_id.in_(course_ids) if course_ids else false())) or 0,
            "classes": db.scalar(select(func.count()).select_from(Schedule).where(Schedule.course_id.in_(course_ids) if course_ids else false())) or 0,
            "submissions": db.scalar(select(func.count()).select_from(Submission).join(Assignment, Submission.assignment_id == Assignment.id).where(Assignment.course_id.in_(course_ids) if course_ids else false())) or 0,
        }
    return {
        "students": db.scalar(select(func.count()).select_from(User).where(User.role == UserRole.student)) or 0,
        "educators": db.scalar(select(func.count()).select_from(User).where(User.role == UserRole.educator)) or 0,
        "courses": db.scalar(select(func.count()).select_from(Course)) or 0,
        "enrollments": db.scalar(select(func.count()).select_from(Enrollment)) or 0,
        "tests_taken": db.scalar(select(func.count()).select_from(TestAttempt)) or 0,
    }


@router.get("/search", response_model=SearchResults)
def global_search(q: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> SearchResults:
    return SearchResults(
        users=db.scalars(select(User).where(or_(User.full_name.ilike(f"%{q}%"), User.email.ilike(f"%{q}%"))).limit(10)).all(),
        courses=db.scalars(select(Course).where(or_(Course.name.ilike(f"%{q}%"), Course.code.ilike(f"%{q}%"), Course.category.ilike(f"%{q}%"))).limit(10)).all(),
        materials=db.scalars(select(Material).where(Material.title.ilike(f"%{q}%")).limit(10)).all(),
        assignments=db.scalars(select(Assignment).where(Assignment.title.ilike(f"%{q}%")).limit(10)).all(),
        tests=db.scalars(select(Test).where(Test.title.ilike(f"%{q}%")).limit(10)).all(),
    )
