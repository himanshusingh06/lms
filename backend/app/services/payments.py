from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Enrollment, FeeScheme, PaymentOrder, PaymentStatus, User


def _amount_for_installment(scheme: FeeScheme, installment_number: int) -> Decimal:
    total = Decimal(str(scheme.total_amount))
    upfront = Decimal(str(scheme.upfront_amount or 0))
    if scheme.installment_count <= 1:
        return total
    if installment_number == 1 and upfront > 0:
        return upfront
    remaining = max(total - upfront, Decimal("0"))
    slots = scheme.installment_count - (1 if upfront > 0 else 0)
    return (remaining / Decimal(slots)).quantize(Decimal("0.01"))


def create_payment_order(db: Session, student: User, scheme: FeeScheme, installment_number: int = 1) -> PaymentOrder:
    due_date = date.today() if installment_number == 1 else date.today() + timedelta(days=scheme.interval_days)
    order = PaymentOrder(
        student_id=student.id,
        course_id=scheme.course_id,
        fee_scheme_id=scheme.id,
        installment_number=installment_number,
        amount=_amount_for_installment(scheme, installment_number),
        due_date=due_date,
        provider=settings.payment_provider,
        provider_order_id=f"LMS-{uuid4().hex}",
    )
    order.payment_url = initiate_phonepe_or_mock(order)
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def initiate_phonepe_or_mock(order: PaymentOrder) -> str:
    if settings.payment_provider.lower() != "phonepe":
        return f"{settings.phonepe_redirect_base_url}/app/payments?mock_order_id={order.id}"

    try:
        token = _phonepe_access_token()
    except Exception:
        if settings.environment == "local" and settings.phonepe_allow_mock_on_sandbox_failure:
            return f"{settings.phonepe_redirect_base_url}/app/payments?phonepe_sandbox_auth=failed&mock_order_id={order.id}"
        raise
    payload = {
        "merchantOrderId": order.provider_order_id,
        "amount": int(Decimal(str(order.amount)) * 100),
        "expireAfter": 1200,
        "paymentFlow": {
            "type": "PG_CHECKOUT",
            "message": "Course fee payment",
            "merchantUrls": {"redirectUrl": settings.phonepe_redirect_url},
        },
    }
    headers = {"Content-Type": "application/json", "Authorization": f"O-Bearer {token}"}
    response = httpx.post(_phonepe_url(settings.phonepe_pay_endpoint), json=payload, headers=headers, timeout=20)
    response.raise_for_status()
    data = response.json()
    return (
        data.get("redirectUrl")
        or data.get("paymentUrl")
        or data.get("data", {}).get("instrumentResponse", {}).get("redirectInfo", {}).get("url")
        or data.get("data", {}).get("redirectUrl")
        or settings.phonepe_redirect_url
    )


def verify_payment(order: PaymentOrder) -> PaymentStatus:
    if settings.payment_provider.lower() != "phonepe":
        return PaymentStatus.late_paid if date.today() > order.due_date else PaymentStatus.paid

    try:
        token = _phonepe_access_token()
    except Exception:
        if settings.environment == "local" and settings.phonepe_allow_mock_on_sandbox_failure:
            return PaymentStatus.late_paid if date.today() > order.due_date else PaymentStatus.paid
        raise
    status_endpoint = settings.phonepe_status_endpoint_template.format(merchant_order_id=order.provider_order_id)
    response = httpx.get(_phonepe_url(status_endpoint), headers={"Authorization": f"O-Bearer {token}"}, timeout=20)
    response.raise_for_status()
    payload = response.json()
    state = str(payload.get("state") or payload.get("status") or payload.get("data", {}).get("state") or "").upper()
    if state in {"COMPLETED", "SUCCESS", "PAID"}:
        return PaymentStatus.late_paid if date.today() > order.due_date else PaymentStatus.paid
    if state in {"FAILED", "CANCELLED"}:
        return PaymentStatus.failed
    return PaymentStatus.pending


def _phonepe_url(endpoint: str) -> str:
    return f"{settings.phonepe_base_url.rstrip('/')}/{endpoint.lstrip('/')}"


def _phonepe_access_token() -> str:
    data = {
        "client_id": settings.phonepe_client_id,
        "client_secret": settings.phonepe_client_secret,
        "client_version": settings.phonepe_client_version,
        "grant_type": "client_credentials",
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    for endpoint in [settings.phonepe_oauth_endpoint, settings.phonepe_oauth_fallback_endpoint]:
        response = httpx.post(_phonepe_url(endpoint), data=data, headers=headers, timeout=20)
        if response.status_code < 400:
            payload = response.json()
            token = payload.get("access_token") or payload.get("token") or payload.get("data", {}).get("access_token")
            if token:
                return token
    response.raise_for_status()
    raise RuntimeError("PhonePe OAuth did not return an access token")


def apply_verified_payment(db: Session, order: PaymentOrder, status: PaymentStatus) -> PaymentOrder:
    scheme = db.get(FeeScheme, order.fee_scheme_id)
    if not scheme:
        return order
    order.status = status
    order.verified_at = datetime.utcnow()
    if status in {PaymentStatus.paid, PaymentStatus.late_paid}:
        order.paid_at = datetime.utcnow()
        enrollment = order.enrollment_id and db.get(Enrollment, order.enrollment_id)
        if not enrollment:
            enrollment = db.scalar(select(Enrollment).where(Enrollment.student_id == order.student_id, Enrollment.course_id == order.course_id))
        if not enrollment:
            enrollment = Enrollment(student_id=order.student_id, course_id=order.course_id)
            db.add(enrollment)
            db.flush()
        order.enrollment_id = enrollment.id
        enrollment.fee_scheme_id = scheme.id
        enrollment.blocked_reason = None
        enrollment.blocked_at = None
        if scheme.scheme_type.value == "one_time":
            # Full payment → access until the course is deleted (effectively far future).
            enrollment.access_until = date.today() + timedelta(days=3650)
        else:
            base_date = max(date.today(), enrollment.access_until or date.today())
            enrollment.access_until = base_date + timedelta(days=scheme.access_days_per_payment)
        enrollment.is_active = True
        enrollment.payment_state = "late_paid" if status == PaymentStatus.late_paid else "active"
        if order.installment_number < scheme.installment_count:
            existing_next = db.scalar(
                select(PaymentOrder).where(
                    PaymentOrder.student_id == order.student_id,
                    PaymentOrder.fee_scheme_id == order.fee_scheme_id,
                    PaymentOrder.installment_number == order.installment_number + 1,
                )
            )
            if not existing_next:
                next_order = PaymentOrder(
                    student_id=order.student_id,
                    course_id=order.course_id,
                    fee_scheme_id=order.fee_scheme_id,
                    enrollment_id=enrollment.id,
                    installment_number=order.installment_number + 1,
                    amount=_amount_for_installment(scheme, order.installment_number + 1),
                    due_date=date.today() + timedelta(days=scheme.interval_days),
                    provider=settings.payment_provider,
                    provider_order_id=f"LMS-{uuid4().hex}",
                )
                next_order.payment_url = initiate_phonepe_or_mock(next_order)
                db.add(next_order)
    db.commit()
    db.refresh(order)
    return order


def mark_overdue_orders(db: Session) -> int:
    orders = db.scalars(select(PaymentOrder).where(PaymentOrder.status == PaymentStatus.pending)).all()
    changed = 0
    for order in orders:
        scheme = db.get(FeeScheme, order.fee_scheme_id)
        if scheme and date.today() > order.due_date + timedelta(days=scheme.grace_days):
            order.status = PaymentStatus.overdue
            enrollment = order.enrollment_id and db.get(Enrollment, order.enrollment_id)
            if enrollment:
                enrollment.is_active = False
                enrollment.payment_state = "overdue"
            changed += 1
    db.commit()
    return changed
