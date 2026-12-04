from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    DonationHistory,
    DonationRequest,
    DonationStatus,
    FoodDonation,
    RequestStatus,
    User,
)


TERMINAL_DONATION_STATUSES = {DonationStatus.cancelled.value, DonationStatus.delivered.value}
ACTIVE_REQUEST_STATUSES = {
    RequestStatus.pending.value,
    RequestStatus.accepted.value,
    RequestStatus.pickup_scheduled.value,
    RequestStatus.picked_up.value,
}


def utc_datetime(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def record_history(db: Session, donation_id: int, actor_id: int, action: str, details: str = ""):
    db.add(DonationHistory(donation_id=donation_id, actor_id=actor_id, action=action, details=details))


def refresh_donation_status(db: Session, donation: FoodDonation) -> str:
    if donation.status in TERMINAL_DONATION_STATUSES:
        return donation.status
    requests = db.scalars(select(DonationRequest).where(DonationRequest.donation_id == donation.id)).all()
    statuses = {request.status for request in requests}

    if any(request.status == RequestStatus.pending.value for request in requests):
        donation.status = DonationStatus.requested.value
    elif RequestStatus.pickup_scheduled.value in statuses:
        donation.status = DonationStatus.pickup_scheduled.value
    elif RequestStatus.accepted.value in statuses:
        donation.status = DonationStatus.accepted.value
    elif RequestStatus.picked_up.value in statuses:
        donation.status = DonationStatus.picked_up.value
    elif (
        RequestStatus.delivered.value in statuses
        and donation.available_quantity <= 0
    ):
        donation.status = DonationStatus.delivered.value
    elif donation.expires_at and utc_datetime(donation.expires_at) <= datetime.now(timezone.utc):
        donation.status = DonationStatus.expired.value
    elif donation.available_quantity > 0:
        donation.status = DonationStatus.available.value
    return donation.status


def donation_response(
    donation: FoodDonation,
    *,
    include_requests: bool = False,
    recipient_id: int | None = None,
) -> dict:
    profile = donation.donor.donor_profile
    status = donation.status
    if (
        status in {DonationStatus.available.value, DonationStatus.requested.value}
        and donation.expires_at
        and utc_datetime(donation.expires_at) <= datetime.now(timezone.utc)
    ):
        status = DonationStatus.expired.value
    data = {
        "id": donation.id,
        "donor_id": donation.donor_id,
        "title": donation.title,
        "description": donation.description,
        "category": donation.category,
        "quantity_total": donation.quantity_total,
        "available_quantity": donation.available_quantity,
        "quantity_unit": donation.quantity_unit,
        "prepared_at": donation.prepared_at,
        "expires_at": donation.expires_at,
        "pickup_address": donation.pickup_address,
        "storage_requirements": donation.storage_requirements,
        "dietary_type": donation.dietary_type,
        "image_url": donation.image_url,
        "additional_instructions": donation.additional_instructions,
        "status": status,
        "created_at": donation.created_at,
        "donor_name": donation.donor.full_name,
        "donor_organization": profile.organization_name if profile else "FoodLoop donor",
        "requests": [],
    }
    if include_requests:
        data["requests"] = [
            request_summary(request)
            for request in donation.requests
            if recipient_id is None or request.recipient_id == recipient_id
        ]
    return data


def request_summary(request: DonationRequest) -> dict:
    profile = request.recipient.ngo_profile
    return {
        "id": request.id,
        "recipient_id": request.recipient_id,
        "recipient_name": request.recipient.full_name,
        "recipient_organization": profile.organization_name if profile else request.recipient.full_name,
        "requested_quantity": request.requested_quantity,
        "meals_required": request.meals_required,
        "pickup_preference": request.pickup_preference,
        "preferred_pickup_at": request.preferred_pickup_at,
        "message": request.message,
        "status": request.status,
        "created_at": request.created_at,
        "scheduled_at": request.pickup.scheduled_at if request.pickup else None,
    }


def donation_request_response(request: DonationRequest) -> dict:
    donation = request.donation
    donor_profile = donation.donor.donor_profile
    recipient_profile = request.recipient.ngo_profile
    return {
        "id": request.id,
        "donation_id": donation.id,
        "donation_title": donation.title,
        "donor_id": donation.donor_id,
        "donor_name": donation.donor.full_name,
        "donor_organization": donor_profile.organization_name if donor_profile else "FoodLoop donor",
        "recipient_id": request.recipient_id,
        "recipient_name": request.recipient.full_name,
        "recipient_organization": recipient_profile.organization_name if recipient_profile else request.recipient.full_name,
        "requested_quantity": request.requested_quantity,
        "meals_required": request.meals_required,
        "pickup_preference": request.pickup_preference,
        "preferred_pickup_at": request.preferred_pickup_at,
        "message": request.message,
        "status": request.status,
        "created_at": request.created_at,
        "scheduled_at": request.pickup.scheduled_at if request.pickup else None,
        "available_quantity": donation.available_quantity,
        "quantity_unit": donation.quantity_unit,
    }