from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import admin_only, get_current_user, staff_or_admin
from app.core.config import settings
from app.core.security import create_token, get_password_hash, verify_password
from app.db.session import get_db
from app.models import EducatorProfile, Notification, StaffProfile, StudentProfile, User, UserRole
from app.schemas.common import (
    BlockAccountIn,
    LoginRequest,
    StudentProfileUpdate,
    StudentRegister,
    Token,
    UserCreate,
    UserDetailRead,
    UserRead,
    UserUpdate,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register/student", response_model=UserRead, status_code=201)
def register_student(payload: StudentRegister, db: Session = Depends(get_db)) -> User:
    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(
        full_name=payload.full_name,
        email=str(payload.email),
        mobile_number=payload.mobile_number,
        hashed_password=get_password_hash(payload.password),
        role=UserRole.student,
    )
    db.add(user)
    db.flush()
    db.add(
        StudentProfile(
            user_id=user.id,
            date_of_birth=payload.date_of_birth,
            gender=payload.gender,
            class_level=payload.class_level,
            school_name=payload.school_name,
            parent_name=payload.parent_name,
            parent_contact_number=payload.parent_contact_number,
            address=payload.address,
            city=payload.city,
            state=payload.state,
            pincode=payload.pincode,
        )
    )
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> Token:
    user = db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    access_token = create_token(
        str(user.id),
        timedelta(minutes=settings.access_token_expire_minutes),
        "access",
        {"role": user.role.value},
    )
    refresh_token = create_token(str(user.id), timedelta(days=settings.refresh_token_expire_days), "refresh")
    return Token(access_token=access_token, refresh_token=refresh_token)


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.put("/me", response_model=UserRead)
def update_me(payload: UserUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> User:
    for key, value in payload.model_dump(exclude_unset=True).items():
        if key in {"full_name", "email", "mobile_number"}:
            setattr(current_user, key, value)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/users", response_model=UserRead, status_code=201)
def create_internal_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_or_admin),
) -> User:
    if payload.role == UserRole.admin and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Only admins can create admins")
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(status_code=409, detail="Email already exists")
    user = User(
        full_name=payload.full_name,
        email=str(payload.email),
        mobile_number=payload.mobile_number,
        hashed_password=get_password_hash(payload.password),
        role=payload.role,
        is_verified=True,
    )
    db.add(user)
    db.flush()
    if payload.role == UserRole.educator:
        db.add(EducatorProfile(user_id=user.id, specialization=payload.specialization))
    elif payload.role == UserRole.staff:
        db.add(StaffProfile(user_id=user.id, department=payload.department, designation=payload.designation))
    db.commit()
    db.refresh(user)
    return user


@router.put("/users/{user_id}", response_model=UserRead)
def update_internal_user(
    user_id: str,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_or_admin),
) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if current_user.role != UserRole.admin and user.role not in {UserRole.student, UserRole.educator}:
        raise HTTPException(status_code=403, detail="Staff cannot edit this access level")
    if payload.role == UserRole.admin and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Only admins can grant admin access")
    data = payload.model_dump(exclude_unset=True)
    for key in ("full_name", "email", "mobile_number", "role", "is_active"):
        if key in data:
            setattr(user, key, data[key])
    if user.role == UserRole.student:
        profile = user.student_profile or StudentProfile(user_id=user.id)
        profile.class_level = profile.class_level
        db.add(profile)
    elif user.role == UserRole.educator:
        profile = user.educator_profile or EducatorProfile(user_id=user.id)
        profile.specialization = data.get("specialization", profile.specialization)
        db.add(profile)
    elif user.role == UserRole.staff:
        profile = user.staff_profile or StaffProfile(user_id=user.id)
        profile.department = data.get("department", profile.department)
        profile.designation = data.get("designation", profile.designation)
        db.add(profile)
    db.commit()
    db.refresh(user)
    return user


@router.put("/users/{user_id}/student-profile", response_model=UserDetailRead)
def update_student_profile(
    user_id: str,
    payload: StudentProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(staff_or_admin),
) -> User:
    """Admin/staff updates all registration data for a student account."""
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.role != UserRole.student:
        raise HTTPException(status_code=400, detail="Only student profiles can be edited")
    profile = user.student_profile or StudentProfile(user_id=user.id)
    profile.date_of_birth = payload.date_of_birth
    profile.gender = payload.gender
    profile.class_level = payload.class_level
    profile.school_name = payload.school_name
    profile.parent_name = payload.parent_name
    profile.parent_contact_number = payload.parent_contact_number
    profile.address = payload.address
    profile.city = payload.city
    profile.state = payload.state
    profile.pincode = payload.pincode
    db.add(profile)
    user.full_name = payload.full_name or user.full_name
    user.mobile_number = payload.mobile_number or user.mobile_number
    db.commit()
    db.refresh(user)
    return user


@router.put("/users/{user_id}/block", response_model=UserDetailRead)
def block_user_account(
    user_id: str,
    payload: BlockAccountIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_only),
) -> User:
    """Admin blocks/suspends an account with a reason shown to the user."""
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot block your own account")
    user.is_active = not payload.blocked
    user.suspended_reason = payload.reason if payload.blocked else None
    if payload.blocked:
        db.add(Notification(user_id=user.id, title="Account suspended", body=payload.reason or "Your account has been suspended.", channel="in_app"))
    else:
        db.add(Notification(user_id=user.id, title="Account restored", body="Your account access has been restored.", channel="in_app"))
    db.commit()
    db.refresh(user)
    return user
