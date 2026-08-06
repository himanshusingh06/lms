from datetime import date, datetime, timedelta

from sqlalchemy import select

from app.core.config import settings
from app.core.security import get_password_hash
from app.db.session import SessionLocal, engine
from app.db.base import Base
from app.models import (
    Announcement,
    Assignment,
    Attendance,
    Batch,
    Course,
    CourseEducator,
    CourseStatus,
    Chapter,
    Discussion,
    Enrollment,
    FeeScheme,
    FeeSchemeType,
    Material,
    Notification,
    PaymentOrder,
    PaymentStatus,
    Quiz,
    Schedule,
    ScheduleStatus,
    Subject,
    StaffProfile,
    StudentProfile,
    Test,
    TestAttempt,
    Topic,
    User,
    UserRole,
    EducatorProfile,
)


def user(db, email: str, role: UserRole, full_name: str) -> User:
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        return existing
    record = User(
        email=email,
        role=role,
        full_name=full_name,
        mobile_number="9999999999",
        hashed_password=get_password_hash("Password123!"),
        is_active=True,
        is_verified=True,
    )
    db.add(record)
    db.flush()
    return record


def run() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        admin = user(db, "admin@rajcoach.in", UserRole.admin, "RAJ PCM AI Admin")
        staff = user(db, "staff@rajcoach.in", UserRole.staff, "Maya Sharma")
        educator = user(db, "educator@rajcoach.in", UserRole.educator, "Dr. Arjun Mehta")
        educator_two = user(db, "educator2@rajcoach.in", UserRole.educator, "Priya Nair")
        student = user(db, "student@rajcoach.in", UserRole.student, "Aarav Kumar")
        if not staff.staff_profile:
            db.add(StaffProfile(user_id=staff.id, department="Operations", designation="Academic Manager"))
        if not educator.educator_profile:
            db.add(EducatorProfile(user_id=educator.id, specialization="Physics and Python"))
        if not educator_two.educator_profile:
            db.add(EducatorProfile(user_id=educator_two.id, specialization="Biology and Academic Mentoring"))
        if not student.student_profile:
            db.add(
                StudentProfile(
                    user_id=student.id,
                    date_of_birth=date(2010, 5, 12),
                    gender="Male",
                    class_level="10",
                    school_name="Delhi Public School",
                    parent_name="Ramesh Kumar",
                    parent_contact_number="9888888888",
                    address="MG Road",
                    city="Gurugram",
                    state="Haryana",
                    pincode="122001",
                )
            )

        courses = [
            ("JEE Foundation Class 10", "JEE-FND-10", "JEE Preparation", 24999, CourseStatus.published),
            ("NEET Biology Mastery", "NEET-BIO-01", "NEET Preparation", 19999, CourseStatus.published),
            ("Python for Beginners", "PY-BEG-01", "Specialized Courses", 6999, CourseStatus.published),
            ("MERN Stack Career Track", "MERN-FT-01", "Specialized Courses", 14999, CourseStatus.published),
            ("Advanced Python Mentorship", "PY-ADV-02", "Specialized Courses", 12999, CourseStatus.draft),
        ]
        created_courses: list[Course] = []
        for name, code, category, price, status in courses:
            course = db.scalar(select(Course).where(Course.code == code))
            if not course:
                course = Course(
                    name=name,
                    code=code,
                    category=category,
                    description=f"Complete coaching program for {name}.",
                    duration="6 months",
                    start_date=date.today(),
                    end_date=date.today() + timedelta(days=180),
                    price=price,
                    discount=1000,
                    status=status,
                    class_level="10-12",
                    educator_id=educator.id,
                )
                db.add(course)
                db.flush()
            created_courses.append(course)
            if not db.scalar(select(CourseEducator).where(CourseEducator.course_id == course.id, CourseEducator.educator_id == educator_two.id)):
                db.add(CourseEducator(course_id=course.id, educator_id=educator_two.id))

        for course in created_courses:
            subject = db.scalar(select(Subject).where(Subject.course_id == course.id))
            if not subject:
                subject = Subject(course_id=course.id, name=f"{course.name} Core Module")
                db.add(subject)
                db.flush()
            chapter = db.scalar(select(Chapter).where(Chapter.subject_id == subject.id))
            if not chapter:
                chapter = Chapter(subject_id=subject.id, title=f"Orientation and fundamentals for {course.name}", sequence=1)
                db.add(chapter)
                db.flush()
            if not db.scalar(select(Topic).where(Topic.chapter_id == chapter.id)):
                db.add(Topic(chapter_id=chapter.id, title="Course kickoff and roadmap", sequence=1))
                db.add(Topic(chapter_id=chapter.id, title="How to use the learning platform", sequence=2))
            if not db.scalar(select(Batch).where(Batch.course_id == course.id)):
                db.add(
                    Batch(
                        course_id=course.id,
                        name=f"{course.name.split()[0]} Batch",
                        capacity=40,
                        start_date=date.today(),
                        end_date=date.today() + timedelta(days=180),
                    )
                )
            if not db.scalar(select(Enrollment).where(Enrollment.student_id == student.id, Enrollment.course_id == course.id)):
                db.add(Enrollment(student_id=student.id, course_id=course.id, progress_percent=35, access_until=date.today() + timedelta(days=30)))
            if not db.scalar(select(FeeScheme).where(FeeScheme.course_id == course.id)):
                db.add_all(
                    [
                        FeeScheme(
                            course_id=course.id,
                            name="Complete Course - One Time",
                            scheme_type=FeeSchemeType.one_time,
                            total_amount=course.price - course.discount,
                            installment_count=1,
                            access_days_per_payment=210,
                            grace_days=3,
                        ),
                        FeeScheme(
                            course_id=course.id,
                            name="Monthly Installments",
                            scheme_type=FeeSchemeType.installments,
                            total_amount=course.price,
                            upfront_amount=max(float(course.price) * 0.25, 1000.0),
                            installment_count=4,
                            interval_days=30,
                            access_days_per_payment=35,
                            grace_days=3,
                        ),
                    ]
                )
            if not db.scalar(select(Schedule).where(Schedule.course_id == course.id)):
                schedule = Schedule(
                    course_id=course.id,
                    educator_id=educator.id,
                    scheduled_date=date.today() + timedelta(days=1),
                    day=(date.today() + timedelta(days=1)).strftime("%A"),
                    start_time="18:00",
                    end_time="19:30",
                    topic=f"Orientation: {course.name}",
                    meeting_link="https://meet.google.com/demo-class",
                    status=ScheduleStatus.upcoming,
                )
                db.add(schedule)
                db.flush()
                db.add(Attendance(schedule_id=schedule.id, student_id=student.id, status="present"))
            if not db.scalar(select(Material).where(Material.course_id == course.id)):
                topic = db.scalar(select(Topic).join(Chapter, Topic.chapter_id == Chapter.id).where(Chapter.subject_id == subject.id).order_by(Topic.sequence.asc()))
                db.add(
                    Material(
                        course_id=course.id,
                        topic_id=topic.id if topic else None,
                        title=f"{course.name} Starter PDF",
                        file_type="PDF",
                        file_url="https://example.com/material.pdf",
                        uploaded_by_id=educator.id,
                    )
                )
            if not db.scalar(select(Assignment).where(Assignment.course_id == course.id)):
                db.add(Assignment(course_id=course.id, title=f"{course.name} Assignment 1", description="Solve the practice set.", assignment_link="https://example.com/assignment-brief", submission_link="https://forms.gle/demo-submission", start_at=datetime.utcnow(), end_at=datetime.utcnow() + timedelta(days=7), due_at=datetime.utcnow() + timedelta(days=7), max_marks=100))
            if not db.scalar(select(Quiz).where(Quiz.course_id == course.id)):
                db.add(Quiz(course_id=course.id, title=f"{course.name} Quiz 1", time_limit_minutes=20, is_published=True))
            test = db.scalar(select(Test).where(Test.course_id == course.id))
            if not test:
                test = Test(course_id=course.id, title=f"{course.name} Weekly Test", test_type="Weekly Test", duration_minutes=90, total_marks=100)
                db.add(test)
                db.flush()
                db.add(TestAttempt(test_id=test.id, student_id=student.id, score=78, rank=4, percentile=88, accuracy=74, time_taken_seconds=4200))
            if not db.scalar(select(Discussion).where(Discussion.course_id == course.id)):
                db.add(Discussion(course_id=course.id, author_id=student.id, title="Doubt about first class", body="When will the recording be available?"))
            if not db.scalar(select(Announcement).where(Announcement.course_id == course.id)):
                db.add(Announcement(course_id=course.id, title="Welcome batch", body="Welcome to your course. Check the schedule tab.", posted_by_id=staff.id))

        if not db.scalar(select(Notification).where(Notification.title == "Welcome to RAJ PCM AI CLASSES")):
            db.add(Notification(user_id=student.id, title="Welcome to RAJ PCM AI CLASSES", body="Your demo enrollment is ready.", channel="in_app"))

        first_scheme = db.scalar(select(FeeScheme).limit(1))
        demo_order_id = f"LMS-DEMO-PENDING-{str(student.id)[:8]}"
        if first_scheme and not db.scalar(select(PaymentOrder).where(PaymentOrder.student_id == student.id)):
            db.add(
                PaymentOrder(
                    student_id=student.id,
                    course_id=first_scheme.course_id,
                    fee_scheme_id=first_scheme.id,
                    installment_number=1,
                    amount=first_scheme.upfront_amount or first_scheme.total_amount,
                    due_date=date.today() + timedelta(days=3),
                    status=PaymentStatus.pending,
                    provider=settings.payment_provider,
                    provider_order_id=demo_order_id,
                    payment_url=f"{settings.phonepe_redirect_base_url}/app/payments?mock_order_id={demo_order_id}",
                )
            )

        db.commit()
        print("Seed complete. Password for all demo users: Password123!")
    finally:
        db.close()


if __name__ == "__main__":
    run()
