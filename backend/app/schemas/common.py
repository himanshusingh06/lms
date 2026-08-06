from datetime import date, datetime
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models import CourseStatus, FeeSchemeType, PaymentStatus, ScheduleStatus, SubmissionStatus, UserRole


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    full_name: str
    email: str
    mobile_number: str | None = None
    role: UserRole
    is_active: bool
    is_verified: bool


class StudentProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    date_of_birth: date | None = None
    gender: str | None = None
    class_level: str | None = None
    school_name: str | None = None
    parent_name: str | None = None
    parent_contact_number: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    pincode: str | None = None


class UserDetailRead(UserRead):
    student_profile: StudentProfileRead | None = None
    suspended_reason: str | None = None


class StudentProfileUpdate(BaseModel):
    full_name: str | None = None
    mobile_number: str | None = None
    date_of_birth: date | None = None
    gender: str | None = None
    class_level: str | None = None
    school_name: str | None = None
    parent_name: str | None = None
    parent_contact_number: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    pincode: str | None = None


class BlockAccountIn(BaseModel):
    reason: str = ""
    blocked: bool = False


class LoginRequest(BaseModel):
    email: str
    password: str


class StudentRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: str
    mobile_number: str
    password: str = Field(min_length=8)
    confirm_password: str = Field(min_length=8)
    date_of_birth: date | None = None
    gender: str | None = None
    class_level: str | None = None
    school_name: str | None = None
    parent_name: str | None = None
    parent_contact_number: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    pincode: str | None = None


class UserCreate(BaseModel):
    full_name: str
    email: str
    mobile_number: str | None = None
    password: str = Field(min_length=8)
    role: UserRole
    specialization: str | None = None
    department: str | None = None
    designation: str | None = None


class UserUpdate(BaseModel):
    full_name: str | None = None
    email: str | None = None
    mobile_number: str | None = None
    role: UserRole | None = None
    is_active: bool | None = None
    specialization: str | None = None
    department: str | None = None
    designation: str | None = None


class CourseIn(BaseModel):
    name: str
    code: str
    category: str
    description: str | None = None
    thumbnail_url: str | None = None
    banner_url: str | None = None
    duration: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    price: float = 0
    discount: float = 0
    status: CourseStatus = CourseStatus.draft
    class_level: str | None = None
    educator_id: UUID | None = None


class CourseRead(CourseIn):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime


class FeeSchemeIn(BaseModel):
    course_id: UUID
    name: str
    scheme_type: FeeSchemeType = FeeSchemeType.one_time
    total_amount: float
    upfront_amount: float = 0
    installment_count: int = Field(default=1, ge=1, le=24)
    interval_days: int = Field(default=30, ge=1)
    grace_days: int = Field(default=3, ge=0)
    access_days_per_payment: int = Field(default=30, ge=1)
    is_active: bool = True


class FeeSchemeUpdate(BaseModel):
    name: str | None = None
    scheme_type: FeeSchemeType | None = None
    total_amount: float | None = None
    upfront_amount: float | None = None
    installment_count: int | None = Field(default=None, ge=1, le=24)
    interval_days: int | None = Field(default=None, ge=1)
    grace_days: int | None = Field(default=None, ge=0)
    access_days_per_payment: int | None = Field(default=None, ge=1)
    is_active: bool | None = None


class EnrollmentAccessIn(BaseModel):
    """Admin grants/updates a student's course access with a chosen plan."""
    fee_scheme_id: UUID | None = None
    access_until: date | None = None
    is_active: bool = True
    access_days: int | None = Field(default=None, ge=1, le=3660)


class EnrollmentBlockIn(BaseModel):
    """Admin blocks access to a specific course for a student with a reason."""
    reason: str
    is_active: bool = False


class EnrollmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    course_id: UUID
    progress_percent: int
    is_active: bool
    access_until: date | None = None
    payment_state: str
    fee_scheme_id: UUID | None = None
    blocked_reason: str | None = None
    blocked_at: datetime | None = None


class PaymentStartIn(BaseModel):
    course_id: UUID
    fee_scheme_id: UUID
    installment_number: int = Field(default=1, ge=1, le=24)


class PaymentVerifyIn(BaseModel):
    order_id: UUID


class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    course_id: UUID
    fee_scheme_id: UUID
    installment_number: int
    amount: float
    due_date: date
    status: PaymentStatus
    payment_url: str | None = None


class FeeSchemeRead(FeeSchemeIn):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime


class PublicCourseDetail(BaseModel):
    """The public course card plus the fee choices needed before checkout."""

    course: CourseRead
    fee_schemes: list[FeeSchemeRead]
    learning_outcomes: list[str]
    live_classes_per_week: int


class ScheduleIn(BaseModel):
    course_id: UUID
    subject_id: UUID | None = None
    educator_id: UUID | None = None
    scheduled_date: date
    day: str
    start_time: str
    end_time: str
    topic: str
    session_type: str = "live_class"
    agenda: str | None = None
    resource_link: str | None = None
    meeting_link: str | None = None
    recording_link: str | None = None
    status: ScheduleStatus = ScheduleStatus.upcoming


class ScheduleRead(ScheduleIn):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime


class MaterialIn(BaseModel):
    course_id: UUID
    topic_id: UUID | None = None
    title: str
    file_type: str
    file_url: str
    version: int = 1


class MaterialRead(MaterialIn):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    uploaded_by_id: UUID | None = None
    created_at: datetime


class AssignmentIn(BaseModel):
    course_id: UUID
    title: str
    description: str | None = None
    assignment_link: str | None = None
    submission_link: str | None = None
    google_form_url: str | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    due_at: datetime | None = None
    max_marks: int = 100


class AssignmentRead(AssignmentIn):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime


class SubmissionIn(BaseModel):
    assignment_id: UUID
    file_url: str | None = None
    answer_text: str | None = None


class SubmissionGradeIn(BaseModel):
    grade: float = Field(ge=0)
    feedback: str | None = None
    status: SubmissionStatus = SubmissionStatus.evaluated


class SubmissionRead(SubmissionIn):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    student_id: UUID
    grade: float | None = None
    feedback: str | None = None
    status: SubmissionStatus
    created_at: datetime


class QuizIn(BaseModel):
    course_id: UUID
    title: str
    time_limit_minutes: int = 30
    is_published: bool = False


class QuizRead(QuizIn):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime


class TestIn(BaseModel):
    course_id: UUID
    title: str
    test_type: str
    duration_minutes: int = 180
    total_marks: int = 300
    google_form_url: str | None = None
    meeting_link: str | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None


class TestRead(TestIn):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime


class DiscussionIn(BaseModel):
    course_id: UUID
    title: str
    body: str


class DiscussionRead(DiscussionIn):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    author_id: UUID
    created_at: datetime


class NotificationIn(BaseModel):
    user_id: UUID | None = None
    title: str
    body: str
    channel: str = "in_app"


class NotificationRead(NotificationIn):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    is_read: bool
    created_at: datetime


class AttendanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    schedule_id: UUID
    student_id: UUID
    status: str
    created_at: datetime


class AttendanceIn(BaseModel):
    schedule_id: UUID
    student_id: UUID
    status: str = "present"


class AttendanceBulkRecord(BaseModel):
    student_id: UUID
    status: str = "present"


class AttendanceBulkIn(BaseModel):
    records: list[AttendanceBulkRecord]


class GradebookRecordIn(BaseModel):
    student_id: UUID
    grade: float | None = Field(default=None, ge=0)
    feedback: str | None = None
    status: SubmissionStatus = SubmissionStatus.evaluated


class GradebookIn(BaseModel):
    records: list[GradebookRecordIn]


class AnnouncementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    course_id: UUID | None = None
    title: str
    body: str
    posted_by_id: UUID | None = None
    created_at: datetime


class GenericRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int


class SearchResults(BaseModel):
    users: list[UserRead]
    courses: list[CourseRead]
    materials: list[MaterialRead]
    assignments: list[AssignmentRead]
    tests: list[TestRead]


class DashboardRead(BaseModel):
    role: UserRole
    metrics: dict[str, int | float]
    courses: list[CourseRead] = []
    assignments: list[AssignmentRead] = []
    payments: list[PaymentRead] = []
    schedules: list[ScheduleRead] = []
    attendance_summary: dict[str, int | float] = {}
    announcements: list[AnnouncementRead] = []
    certificates: list[str] = []
