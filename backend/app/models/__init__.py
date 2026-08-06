import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Index, Integer, Numeric, String, Text, TypeDecorator, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class GUID(TypeDecorator):
    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


class UserRole(str, enum.Enum):
    student = "student"
    educator = "educator"
    staff = "staff"
    admin = "admin"


class CourseStatus(str, enum.Enum):
    draft = "draft"
    published = "published"
    archived = "archived"


class ScheduleStatus(str, enum.Enum):
    upcoming = "upcoming"
    live = "live"
    completed = "completed"
    cancelled = "cancelled"
    rescheduled = "rescheduled"


class SubmissionStatus(str, enum.Enum):
    submitted = "submitted"
    evaluated = "evaluated"
    late = "late"


class PaymentStatus(str, enum.Enum):
    pending = "pending"
    paid = "paid"
    failed = "failed"
    late_paid = "late_paid"
    overdue = "overdue"


class FeeSchemeType(str, enum.Enum):
    one_time = "one_time"
    installments = "installments"
    subscription = "subscription"


def uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(GUID(), primary_key=True, default=uuid.uuid4)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Role(Base, TimestampMixin):
    __tablename__ = "roles"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[UserRole] = mapped_column(Enum(UserRole), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)


class Permission(Base, TimestampMixin):
    __tablename__ = "permissions"
    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)


class User(Base, TimestampMixin):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = uuid_pk()
    full_name: Mapped[str] = mapped_column(String(160), index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    mobile_number: Mapped[str | None] = mapped_column(String(25), index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    profile_photo_url: Mapped[str | None] = mapped_column(String(500))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    suspended_reason: Mapped[str | None] = mapped_column(Text)
    student_profile: Mapped["StudentProfile"] = relationship(back_populates="user", uselist=False)
    educator_profile: Mapped["EducatorProfile"] = relationship(back_populates="user", uselist=False)
    staff_profile: Mapped["StaffProfile"] = relationship(back_populates="user", uselist=False)


class StudentProfile(Base, TimestampMixin):
    __tablename__ = "students"
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    date_of_birth: Mapped[datetime | None] = mapped_column(Date)
    gender: Mapped[str | None] = mapped_column(String(30))
    class_level: Mapped[str | None] = mapped_column(String(30), index=True)
    school_name: Mapped[str | None] = mapped_column(String(200))
    parent_name: Mapped[str | None] = mapped_column(String(160))
    parent_contact_number: Mapped[str | None] = mapped_column(String(25))
    address: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str | None] = mapped_column(String(100))
    pincode: Mapped[str | None] = mapped_column(String(12))
    user: Mapped[User] = relationship(back_populates="student_profile")


class EducatorProfile(Base, TimestampMixin):
    __tablename__ = "educators"
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    specialization: Mapped[str | None] = mapped_column(String(180), index=True)
    bio: Mapped[str | None] = mapped_column(Text)
    user: Mapped[User] = relationship(back_populates="educator_profile")


class StaffProfile(Base, TimestampMixin):
    __tablename__ = "management_staff"
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    department: Mapped[str | None] = mapped_column(String(120), index=True)
    designation: Mapped[str | None] = mapped_column(String(120))
    user: Mapped[User] = relationship(back_populates="staff_profile")


class Course(Base, TimestampMixin):
    __tablename__ = "courses"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(200), index=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(120), index=True)
    description: Mapped[str | None] = mapped_column(Text)
    thumbnail_url: Mapped[str | None] = mapped_column(String(500))
    banner_url: Mapped[str | None] = mapped_column(String(500))
    duration: Mapped[str | None] = mapped_column(String(80))
    start_date: Mapped[datetime | None] = mapped_column(Date)
    end_date: Mapped[datetime | None] = mapped_column(Date)
    price: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    discount: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    status: Mapped[CourseStatus] = mapped_column(Enum(CourseStatus), default=CourseStatus.draft, index=True)
    class_level: Mapped[str | None] = mapped_column(String(50), index=True)
    educator_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"))
    subjects: Mapped[list["Subject"]] = relationship(back_populates="course", cascade="all, delete-orphan")


class CourseEducator(Base, TimestampMixin):
    __tablename__ = "course_educators"
    __table_args__ = (UniqueConstraint("course_id", "educator_id", name="uq_course_educator"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    course_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    educator_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True)


class Batch(Base, TimestampMixin):
    __tablename__ = "batches"
    id: Mapped[uuid.UUID] = uuid_pk()
    course_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    capacity: Mapped[int] = mapped_column(Integer, default=50)
    start_date: Mapped[datetime | None] = mapped_column(Date)
    end_date: Mapped[datetime | None] = mapped_column(Date)


class Enrollment(Base, TimestampMixin):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("student_id", "course_id", name="uq_student_course"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    student_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    batch_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("batches.id"))
    progress_percent: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    access_until: Mapped[datetime | None] = mapped_column(Date)
    payment_state: Mapped[str] = mapped_column(String(40), default="active")
    fee_scheme_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("fee_schemes.id"), index=True)
    blocked_reason: Mapped[str | None] = mapped_column(Text)
    blocked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class FeeScheme(Base, TimestampMixin):
    __tablename__ = "fee_schemes"
    id: Mapped[uuid.UUID] = uuid_pk()
    course_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    scheme_type: Mapped[FeeSchemeType] = mapped_column(Enum(FeeSchemeType), default=FeeSchemeType.one_time, index=True)
    total_amount: Mapped[float] = mapped_column(Numeric(10, 2))
    upfront_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    installment_count: Mapped[int] = mapped_column(Integer, default=1)
    interval_days: Mapped[int] = mapped_column(Integer, default=30)
    grace_days: Mapped[int] = mapped_column(Integer, default=3)
    access_days_per_payment: Mapped[int] = mapped_column(Integer, default=30)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


class PaymentOrder(Base, TimestampMixin):
    __tablename__ = "payment_orders"
    id: Mapped[uuid.UUID] = uuid_pk()
    student_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    fee_scheme_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("fee_schemes.id", ondelete="CASCADE"), index=True)
    enrollment_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("enrollments.id", ondelete="SET NULL"), index=True)
    installment_number: Mapped[int] = mapped_column(Integer, default=1)
    amount: Mapped[float] = mapped_column(Numeric(10, 2))
    due_date: Mapped[datetime] = mapped_column(Date, index=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[PaymentStatus] = mapped_column(Enum(PaymentStatus), default=PaymentStatus.pending, index=True)
    provider: Mapped[str] = mapped_column(String(40), default="mock")
    provider_order_id: Mapped[str | None] = mapped_column(String(120), unique=True, index=True)
    provider_transaction_id: Mapped[str | None] = mapped_column(String(160), index=True)
    payment_url: Mapped[str | None] = mapped_column(String(800))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Subject(Base, TimestampMixin):
    __tablename__ = "subjects"
    id: Mapped[uuid.UUID] = uuid_pk()
    course_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    course: Mapped[Course] = relationship(back_populates="subjects")


class Chapter(Base, TimestampMixin):
    __tablename__ = "chapters"
    id: Mapped[uuid.UUID] = uuid_pk()
    subject_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("subjects.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    sequence: Mapped[int] = mapped_column(Integer, default=1)


class Topic(Base, TimestampMixin):
    __tablename__ = "topics"
    id: Mapped[uuid.UUID] = uuid_pk()
    chapter_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("chapters.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(220), index=True)
    sequence: Mapped[int] = mapped_column(Integer, default=1)


class Schedule(Base, TimestampMixin):
    __tablename__ = "schedules"
    id: Mapped[uuid.UUID] = uuid_pk()
    course_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    subject_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("subjects.id"))
    educator_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"))
    scheduled_date: Mapped[datetime] = mapped_column(Date, index=True)
    day: Mapped[str] = mapped_column(String(20))
    start_time: Mapped[str] = mapped_column(String(10))
    end_time: Mapped[str] = mapped_column(String(10))
    topic: Mapped[str] = mapped_column(String(220))
    session_type: Mapped[str] = mapped_column(String(40), default="live_class", index=True)
    agenda: Mapped[str | None] = mapped_column(Text)
    resource_link: Mapped[str | None] = mapped_column(String(500))
    meeting_link: Mapped[str | None] = mapped_column(String(500))
    recording_link: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[ScheduleStatus] = mapped_column(Enum(ScheduleStatus), default=ScheduleStatus.upcoming, index=True)


class Material(Base, TimestampMixin):
    __tablename__ = "materials"
    id: Mapped[uuid.UUID] = uuid_pk()
    course_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    topic_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("topics.id"))
    title: Mapped[str] = mapped_column(String(220), index=True)
    file_type: Mapped[str] = mapped_column(String(30), index=True)
    file_url: Mapped[str] = mapped_column(String(500))
    version: Mapped[int] = mapped_column(Integer, default=1)
    uploaded_by_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"))


class Assignment(Base, TimestampMixin):
    __tablename__ = "assignments"
    id: Mapped[uuid.UUID] = uuid_pk()
    course_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(220), index=True)
    description: Mapped[str | None] = mapped_column(Text)
    assignment_link: Mapped[str | None] = mapped_column(String(500))
    submission_link: Mapped[str | None] = mapped_column(String(500))
    google_form_url: Mapped[str | None] = mapped_column(String(500))
    start_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    max_marks: Mapped[int] = mapped_column(Integer, default=100)


class Submission(Base, TimestampMixin):
    __tablename__ = "submissions"
    id: Mapped[uuid.UUID] = uuid_pk()
    assignment_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("assignments.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    file_url: Mapped[str | None] = mapped_column(String(500))
    answer_text: Mapped[str | None] = mapped_column(Text)
    grade: Mapped[float | None] = mapped_column(Numeric(6, 2))
    feedback: Mapped[str | None] = mapped_column(Text)
    status: Mapped[SubmissionStatus] = mapped_column(Enum(SubmissionStatus), default=SubmissionStatus.submitted)


class Quiz(Base, TimestampMixin):
    __tablename__ = "quizzes"
    id: Mapped[uuid.UUID] = uuid_pk()
    course_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(220), index=True)
    time_limit_minutes: Mapped[int] = mapped_column(Integer, default=30)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)


class Question(Base, TimestampMixin):
    __tablename__ = "questions"
    id: Mapped[uuid.UUID] = uuid_pk()
    quiz_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("quizzes.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(Text)
    question_type: Mapped[str] = mapped_column(String(40), index=True)
    options_json: Mapped[str | None] = mapped_column(Text)
    correct_answer_json: Mapped[str | None] = mapped_column(Text)
    marks: Mapped[int] = mapped_column(Integer, default=1)


class Test(Base, TimestampMixin):
    __tablename__ = "tests"
    id: Mapped[uuid.UUID] = uuid_pk()
    course_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(220), index=True)
    test_type: Mapped[str] = mapped_column(String(80), index=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=180)
    total_marks: Mapped[int] = mapped_column(Integer, default=300)
    google_form_url: Mapped[str | None] = mapped_column(String(500))
    meeting_link: Mapped[str | None] = mapped_column(String(500))
    start_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)


class TestAttempt(Base, TimestampMixin):
    __tablename__ = "test_attempts"
    id: Mapped[uuid.UUID] = uuid_pk()
    test_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("tests.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    score: Mapped[float] = mapped_column(Numeric(8, 2), default=0)
    rank: Mapped[int | None] = mapped_column(Integer)
    percentile: Mapped[float | None] = mapped_column(Numeric(5, 2))
    accuracy: Mapped[float | None] = mapped_column(Numeric(5, 2))
    time_taken_seconds: Mapped[int | None] = mapped_column(Integer)


class Attendance(Base, TimestampMixin):
    __tablename__ = "attendance"
    __table_args__ = (UniqueConstraint("schedule_id", "student_id", name="uq_schedule_student_attendance"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    schedule_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("schedules.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="present", index=True)


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(180))
    body: Mapped[str] = mapped_column(Text)
    channel: Mapped[str] = mapped_column(String(30), default="in_app")
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)


class Announcement(Base, TimestampMixin):
    __tablename__ = "announcements"
    id: Mapped[uuid.UUID] = uuid_pk()
    course_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(180))
    body: Mapped[str] = mapped_column(Text)
    posted_by_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"))


class Discussion(Base, TimestampMixin):
    __tablename__ = "discussions"
    id: Mapped[uuid.UUID] = uuid_pk()
    course_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    author_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(220), index=True)
    body: Mapped[str] = mapped_column(Text)


class Comment(Base, TimestampMixin):
    __tablename__ = "comments"
    id: Mapped[uuid.UUID] = uuid_pk()
    discussion_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("discussions.id", ondelete="CASCADE"), index=True)
    author_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("comments.id"))
    body: Mapped[str] = mapped_column(Text)


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"
    id: Mapped[uuid.UUID] = uuid_pk()
    actor_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("users.id"), index=True)
    action: Mapped[str] = mapped_column(String(140), index=True)
    entity: Mapped[str] = mapped_column(String(120), index=True)
    entity_id: Mapped[str | None] = mapped_column(String(80), index=True)
    metadata_json: Mapped[str | None] = mapped_column(Text)


Index("ix_courses_search", Course.name, Course.code, Course.category)
Index("ix_users_search", User.full_name, User.email, User.mobile_number)
