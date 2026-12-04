from fastapi import APIRouter, Depends
from datetime import datetime, timedelta, timezone
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import DonationRequest, DonationStatus, FoodDonation, Notification, PickupDelivery, RequestStatus, User, UserRole
from app.schemas import DashboardStats
from app.services.expiry import expire_donations
from app.services.matching import expiry_level
from app.services.analytics import dashboard_quantity_metrics
from app.services.matching import score_ngos

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
def dashboard_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    expire_donations(db)
    if user.role == UserRole.donor:
        donations = db.scalar(select(func.count(FoodDonation.id)).where(FoodDonation.donor_id == user.id)) or 0
        available = db.scalar(
            select(func.count(FoodDonation.id)).where(
                FoodDonation.donor_id == user.id,
                FoodDonation.status.in_([
                    DonationStatus.available.value,
                    DonationStatus.requested.value,
                    DonationStatus.accepted.value,
                    DonationStatus.pickup_scheduled.value,
                    DonationStatus.picked_up.value,
                ]),
                FoodDonation.available_quantity > 0,
            )
        ) or 0
        requests = db.scalar(
            select(func.count(DonationRequest.id))
            .join(FoodDonation)
            .where(FoodDonation.donor_id == user.id)
        ) or 0
        completed = db.scalar(
            select(func.count(DonationRequest.id))
            .join(FoodDonation)
            .where(FoodDonation.donor_id == user.id, DonationRequest.status == RequestStatus.delivered.value)
        ) or 0
    elif user.role == UserRole.recipient:
        donations = db.scalar(select(func.count(DonationRequest.id)).where(DonationRequest.recipient_id == user.id)) or 0
        available = db.scalar(
            select(func.count(FoodDonation.id)).where(
                FoodDonation.status.in_([
                    DonationStatus.available.value,
                    DonationStatus.requested.value,
                    DonationStatus.accepted.value,
                    DonationStatus.pickup_scheduled.value,
                    DonationStatus.picked_up.value,
                ]),
                FoodDonation.available_quantity > 0,
            )
        ) or 0
        requests = donations
        completed = db.scalar(
            select(func.count(DonationRequest.id)).where(
                DonationRequest.recipient_id == user.id, DonationRequest.status == RequestStatus.delivered.value
            )
        ) or 0
    else:
        donations = db.scalar(select(func.count(FoodDonation.id))) or 0
        available = db.scalar(
            select(func.count(FoodDonation.id)).where(
                FoodDonation.status.in_([
                    DonationStatus.available.value,
                    DonationStatus.requested.value,
                    DonationStatus.accepted.value,
                    DonationStatus.pickup_scheduled.value,
                    DonationStatus.picked_up.value,
                ]),
                FoodDonation.available_quantity > 0,
            )
        ) or 0
        requests = db.scalar(select(func.count(DonationRequest.id))) or 0
        completed = db.scalar(
            select(func.count(DonationRequest.id)).where(DonationRequest.status == RequestStatus.delivered.value)
        ) or 0
    now = datetime.now(timezone.utc)
    expiry_query = select(func.count(FoodDonation.id)).where(
        FoodDonation.status.not_in([DonationStatus.expired.value, DonationStatus.cancelled.value, DonationStatus.delivered.value]),
        FoodDonation.available_quantity > 0,
        FoodDonation.expires_at > now,
        FoodDonation.expires_at <= now + timedelta(hours=24),
    )
    if user.role == UserRole.donor:
        expiry_query = expiry_query.where(FoodDonation.donor_id == user.id)
    elif user.role == UserRole.recipient:
        expiry_query = expiry_query.where(FoodDonation.status.in_([
            DonationStatus.available.value,
            DonationStatus.requested.value,
            DonationStatus.accepted.value,
            DonationStatus.pickup_scheduled.value,
            DonationStatus.picked_up.value,
        ]))
    approaching_expiry = db.scalar(expiry_query) or 0
    expired_query = select(func.count(FoodDonation.id)).where(FoodDonation.status == DonationStatus.expired.value)
    if user.role == UserRole.donor:
        expired_query = expired_query.where(FoodDonation.donor_id == user.id)
    elif user.role == UserRole.recipient:
        expired_query = expired_query.join(DonationRequest).where(DonationRequest.recipient_id == user.id)
    expired = db.scalar(expired_query) or 0
    pickup_query = (
        select(func.count(PickupDelivery.id))
        .join(DonationRequest, DonationRequest.id == PickupDelivery.request_id)
        .join(FoodDonation, FoodDonation.id == DonationRequest.donation_id)
        .where(PickupDelivery.completed_at.is_(None))
    )
    if user.role == UserRole.donor:
        pickup_query = pickup_query.where(FoodDonation.donor_id == user.id)
    elif user.role == UserRole.recipient:
        pickup_query = pickup_query.where(DonationRequest.recipient_id == user.id)
    active_pickups = db.scalar(pickup_query) or 0
    active_query = select(FoodDonation).options(
        selectinload(FoodDonation.donor).selectinload(User.donor_profile)
    ).where(
        FoodDonation.status.in_([
            DonationStatus.available.value,
            DonationStatus.requested.value,
            DonationStatus.accepted.value,
            DonationStatus.pickup_scheduled.value,
            DonationStatus.picked_up.value,
        ]),
        FoodDonation.available_quantity > 0,
    )
    if user.role == UserRole.donor:
        active_query = active_query.where(FoodDonation.donor_id == user.id)
    recommendations = 0
    for donation in db.scalars(active_query).all():
        matches = score_ngos(db, donation)
        if user.role == UserRole.recipient:
            recommendations += 1 if any(match["ngo_id"] == user.id for match in matches) else 0
        else:
            recommendations += len(matches)
    quantity_breakdown = dashboard_quantity_metrics(db, user)
    return DashboardStats(
        donations=donations,
        available=available,
        requests=requests,
        completed=completed,
        people_served=completed * 4,
        approaching_expiry=approaching_expiry,
        expired=expired,
        active_pickups=active_pickups,
        recommendations=recommendations,
        quantity_breakdown=quantity_breakdown,
    )
