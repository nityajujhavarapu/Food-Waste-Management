import csv
import io
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import require_roles
from app.database import get_db
from app.models import (
    DonationRequest,
    DonationStatus,
    FoodDonation,
    RequestStatus,
    User,
    UserRole,
)
from app.seed_demo import reset_demo, seed_demo


router = APIRouter(prefix="/api/admin", tags=["administration"])
admin_only = require_roles(UserRole.admin)


@router.get("/users")
def list_users(_admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    result = []
    for user in users:
        profile = user.donor_profile or user.ngo_profile
        result.append({
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "organization_name": profile.organization_name if profile else ("FoodLoop Administration" if user.role == "admin" else ""),
            "is_active": user.is_active,
            "created_at": user.created_at,
        })
    return result


@router.patch("/users/{user_id}/status")
def set_user_status(
    user_id: int,
    payload: dict,
    _admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if user.email == "admin@foodloop.demo":
        raise HTTPException(status_code=409, detail="The demonstration administrator cannot be deactivated")
    is_active = payload.get("is_active")
    if not isinstance(is_active, bool):
        raise HTTPException(status_code=422, detail="is_active must be a boolean")
    user.is_active = is_active
    db.commit()
    return {"id": user.id, "is_active": user.is_active}


@router.get("/analytics")
def platform_analytics(_admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    category_rows = db.execute(
        select(FoodDonation.category, func.count(FoodDonation.id))
        .group_by(FoodDonation.category)
        .order_by(func.count(FoodDonation.id).desc())
    ).all()
    successful = db.scalar(
        select(func.count(DonationRequest.id)).where(DonationRequest.status == RequestStatus.delivered.value)
    ) or 0
    expired = db.scalar(
        select(func.count(FoodDonation.id)).where(FoodDonation.status == DonationStatus.expired.value)
    ) or 0

    donor_rows = db.execute(
        select(User.full_name, func.count(FoodDonation.id))
        .join(FoodDonation, FoodDonation.donor_id == User.id)
        .where(User.role == "donor")
        .group_by(User.id, User.full_name)
        .order_by(func.count(FoodDonation.id).desc())
    ).all()
    ngo_rows = db.execute(
        select(User.full_name, func.count(DonationRequest.id))
        .join(DonationRequest, DonationRequest.recipient_id == User.id)
        .group_by(User.id, User.full_name)
        .order_by(func.count(DonationRequest.id).desc())
    ).all()

    now = datetime.now(timezone.utc)
    monthly = defaultdict(int)
    for value in db.scalars(select(FoodDonation.created_at)).all():
        dt = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
        monthly[dt.strftime("%Y-%m")] += 1
    monthly_rows = [{"month": key, "donations": monthly[key]} for key in sorted(monthly)]

    return {
        "category_distribution": [{"category": row[0], "count": row[1]} for row in category_rows],
        "successful_vs_expired": [
            {"name": "Delivered", "value": successful},
            {"name": "Expired", "value": expired},
        ],
        "donor_contributions": [{"name": row[0], "value": row[1]} for row in donor_rows],
        "ngo_collections": [{"name": row[0], "value": row[1]} for row in ngo_rows],
        "monthly_trends": monthly_rows,
        "summary": {
            "pending_requests": db.scalar(
                select(func.count(DonationRequest.id)).where(DonationRequest.status == RequestStatus.pending.value)
            ) or 0,
            "completed_deliveries": successful,
            "estimated_meals": successful * 4,
        },
    }


@router.get("/export/csv")
def export_csv(_admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "title", "donor", "category", "quantity", "unit", "status", "expires_at"])
    rows = db.execute(
        select(FoodDonation, User.full_name).join(User, User.id == FoodDonation.donor_id).order_by(FoodDonation.id)
    ).all()
    for donation, donor_name in rows:
        writer.writerow([
            donation.id,
            donation.title,
            donor_name,
            donation.category,
            donation.quantity_total,
            donation.quantity_unit,
            donation.status,
            donation.expires_at.isoformat() if donation.expires_at else "",
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=foodloop-donations.csv"},
    )


@router.post("/demo/seed")
def seed_demo_endpoint(_admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    return seed_demo(db)


@router.post("/demo/reset")
def reset_demo_endpoint(_admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    return reset_demo(db)
