from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user, require_roles
from app.database import get_db
from app.models import (
    DonationHistory,
    DonationRequest,
    DonationStatus,
    FoodDonation,
    Notification,
    RequestStatus,
    User,
    UserRole,
)
from app.schemas import DonationCreate, DonationResponse, DonationUpdate
from app.services.donations import donation_response, record_history, refresh_donation_status, utc_datetime
from app.services.images import remove_image, store_image
from app.services.notifications import add_notification

router = APIRouter(prefix="/api/donations", tags=["donations"])

ACTIVE_STATUSES = [
    DonationStatus.available.value,
    DonationStatus.requested.value,
    DonationStatus.accepted.value,
    DonationStatus.pickup_scheduled.value,
    DonationStatus.picked_up.value,
]
EDITABLE_STATUSES = set(ACTIVE_STATUSES + [DonationStatus.expired.value])


def _can_manage(donation: FoodDonation, user: User):
    if user.role != UserRole.admin.value and donation.donor_id != user.id:
        raise HTTPException(status_code=403, detail="You can only manage your organization's donations")


def _valid_image_url(image_url: str | None):
    if image_url is not None and not image_url.startswith("/uploads/"):
        raise HTTPException(status_code=422, detail="Upload donation images using the image upload endpoint")


@router.get("/categories", response_model=list[str])
def list_categories(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = select(FoodDonation.category).distinct().order_by(FoodDonation.category)
    if user.role == UserRole.donor:
        query = query.where(FoodDonation.donor_id == user.id)
    elif user.role == UserRole.recipient:
        query = query.where(
            FoodDonation.status.in_(ACTIVE_STATUSES),
            FoodDonation.available_quantity > 0,
        )
    return list(db.scalars(query))


@router.post("/images", status_code=status.HTTP_201_CREATED)
async def upload_donation_image(
    image: UploadFile = File(...),
    _user: User = Depends(require_roles(UserRole.donor)),
):
    return {"image_url": await store_image(image)}


@router.get("", response_model=list[DonationResponse])
def list_donations(
    search: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=80),
    min_quantity: Decimal | None = Query(default=None, ge=0),
    max_quantity: Decimal | None = Query(default=None, gt=0),
    expires_before: datetime | None = None,
    location: str | None = Query(default=None, max_length=160),
    sort: Literal["newest", "expiry"] = "newest",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = select(FoodDonation).options(
        selectinload(FoodDonation.donor).selectinload(User.donor_profile)
    )
    if user.role == UserRole.donor:
        query = query.where(FoodDonation.donor_id == user.id)
    elif user.role == UserRole.recipient:
        query = query.where(
            FoodDonation.status.in_(ACTIVE_STATUSES),
            FoodDonation.available_quantity > 0,
            FoodDonation.expires_at > datetime.now(timezone.utc),
        )
    if search:
        query = query.where(FoodDonation.title.ilike(f"%{search.strip()}%"))
    if category:
        query = query.where(FoodDonation.category.ilike(category.strip()))
    if min_quantity is not None:
        query = query.where(FoodDonation.available_quantity >= min_quantity)
    if max_quantity is not None:
        query = query.where(FoodDonation.available_quantity <= max_quantity)
    if expires_before:
        query = query.where(FoodDonation.expires_at <= utc_datetime(expires_before))
    if location:
        query = query.where(FoodDonation.pickup_address.ilike(f"%{location.strip()}%"))
    query = query.order_by(
        FoodDonation.expires_at.asc()
        if sort == "expiry"
        else FoodDonation.created_at.desc()
    ).limit(100)
    return [donation_response(item) for item in db.scalars(query).all()]


@router.post("", response_model=DonationResponse, status_code=status.HTTP_201_CREATED)
def create_donation(
    payload: DonationCreate,
    user: User = Depends(require_roles(UserRole.donor)),
    db: Session = Depends(get_db),
):
    _valid_image_url(payload.image_url)
    donation = FoodDonation(
        donor_id=user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        quantity_total=float(payload.quantity_total),
        available_quantity=payload.quantity_total,
        quantity_unit=payload.quantity_unit.strip().lower(),
        category=payload.category.strip(),
        prepared_at=payload.prepared_at,
        expires_at=payload.expires_at,
        pickup_address=payload.pickup_address.strip(),
        storage_requirements=payload.storage_requirements.strip(),
        dietary_type=payload.dietary_type.value,
        image_url=payload.image_url,
        additional_instructions=payload.additional_instructions.strip(),
    )
    db.add(donation)
    db.flush()
    record_history(db, donation.id, user.id, "created", f"Listed {payload.quantity_total} {payload.quantity_unit}")
    ngo_ids = db.scalars(select(User.id).join(User.ngo_profile).where(User.role == UserRole.recipient.value, User.is_active.is_(True))).all()
    for ngo_id in ngo_ids:
        add_notification(
            db,
            ngo_id,
            "New food donation available",
            f"{payload.title.strip()} is available for {payload.quantity_total} {payload.quantity_unit}.",
            "donation",
            f"donation-created:{donation.id}",
        )
    db.commit()
    db.refresh(donation)
    return donation_response(donation)


@router.get("/{donation_id}", response_model=DonationResponse)
def get_donation(
    donation_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    donation = db.scalar(
        select(FoodDonation)
        .options(
            selectinload(FoodDonation.donor).selectinload(User.donor_profile),
            selectinload(FoodDonation.requests)
            .selectinload(DonationRequest.recipient)
            .selectinload(User.ngo_profile),
            selectinload(FoodDonation.requests).selectinload(DonationRequest.pickup),
        )
        .where(FoodDonation.id == donation_id)
    )
    if donation is None:
        raise HTTPException(status_code=404, detail="Donation not found")
    if user.role == UserRole.donor.value and donation.donor_id != user.id:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    if user.role == UserRole.recipient.value:
        own_request = any(request.recipient_id == user.id for request in donation.requests)
        if donation.status not in ACTIVE_STATUSES and not own_request:
            raise HTTPException(status_code=404, detail="Donation not found")
    return donation_response(
        donation,
        include_requests=True,
        recipient_id=None if user.role != UserRole.recipient.value else user.id,
    )


@router.patch("/{donation_id}", response_model=DonationResponse)
def update_donation(
    donation_id: int,
    payload: DonationUpdate,
    user: User = Depends(require_roles(UserRole.donor, UserRole.admin)),
    db: Session = Depends(get_db),
):
    donation = db.scalar(
        select(FoodDonation).where(FoodDonation.id == donation_id).with_for_update()
    )
    if donation is None:
        raise HTTPException(status_code=404, detail="Donation not found")
    _can_manage(donation, user)
    if donation.status not in EDITABLE_STATUSES:
        raise HTTPException(status_code=409, detail="This donation can no longer be edited")

    changes = payload.model_dump(exclude_unset=True)
    if "prepared_at" in changes and changes["prepared_at"] is None:
        raise HTTPException(status_code=422, detail="Preparation time is required")
    if "expires_at" in changes and changes["expires_at"] is None:
        raise HTTPException(status_code=422, detail="Expiry time is required")
    new_prepared = changes.get("prepared_at", donation.prepared_at)
    new_expiry = changes.get("expires_at", donation.expires_at)
    if new_prepared and new_expiry and utc_datetime(new_expiry) <= utc_datetime(new_prepared):
        raise HTTPException(status_code=422, detail="Expiry must be later than preparation")
    if new_expiry and utc_datetime(new_expiry) <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Expiry must be in the future")

    if "image_url" in changes and changes["image_url"] != donation.image_url:
        _valid_image_url(changes["image_url"])
    old_image = donation.image_url
    reserved = max(
        Decimal("0"),
        Decimal(str(donation.quantity_total)) - Decimal(donation.available_quantity),
    )
    if "quantity_unit" in changes and changes["quantity_unit"] != donation.quantity_unit and reserved > 0:
        raise HTTPException(status_code=409, detail="Quantity unit cannot change while requests are reserved")
    if "quantity_total" in changes and changes["quantity_total"] is not None:
        new_total = changes.pop("quantity_total")
        if new_total < reserved:
            raise HTTPException(status_code=409, detail="Total quantity cannot be lower than already requested")
        donation.quantity_total = float(new_total)
        donation.available_quantity = new_total - reserved

    for key, value in changes.items():
        if key == "dietary_type" and value is not None:
            value = value.value
        if value is not None or key == "image_url":
            setattr(donation, key, value)
    refresh_donation_status(db, donation)
    record_history(db, donation.id, user.id, "updated", "Donation listing updated")
    db.commit()
    db.refresh(donation)
    if old_image != donation.image_url:
        remove_image(old_image)
    return donation_response(donation)


@router.delete("/{donation_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_donation(
    donation_id: int,
    user: User = Depends(require_roles(UserRole.donor, UserRole.admin)),
    db: Session = Depends(get_db),
):
    donation = db.scalar(
        select(FoodDonation).where(FoodDonation.id == donation_id).with_for_update()
    )
    if donation is None:
        raise HTTPException(status_code=404, detail="Donation not found")
    _can_manage(donation, user)
    if donation.status in {DonationStatus.cancelled.value, DonationStatus.delivered.value, DonationStatus.picked_up.value}:
        raise HTTPException(status_code=409, detail="This donation can no longer be cancelled")
    active_requests = db.scalars(
        select(DonationRequest).where(
            DonationRequest.donation_id == donation.id,
            DonationRequest.status.in_([
                RequestStatus.pending.value,
                RequestStatus.accepted.value,
                RequestStatus.pickup_scheduled.value,
            ]),
        )
    ).all()
    for request in active_requests:
        request.status = RequestStatus.cancelled.value
        db.execute(
            update(FoodDonation)
            .where(FoodDonation.id == donation.id)
            .values(available_quantity=FoodDonation.available_quantity + request.requested_quantity)
        )
        db.add(Notification(
            user_id=request.recipient_id,
            title="Donation cancelled",
            message=f"{donation.title} is no longer available.",
        ))
    donation.status = DonationStatus.cancelled.value
    record_history(db, donation.id, user.id, "cancelled", "Donation cancelled by donor")
    db.commit()
    return None
