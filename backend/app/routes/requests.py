from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user, require_roles
from app.database import get_db
from app.models import (
    DonationRequest,
    DonationStatus,
    FoodDonation,
    Notification,
    PickupDelivery,
    RequestStatus,
    User,
    UserRole,
)
from app.schemas import (
    DonationRequestCreate,
    DonationRequestResponse,
    PickupSchedule,
    RequestDecision,
    RequestProgress,
    TrackingUpdate,
)
from app.services.donations import (
    donation_request_response,
    record_history,
    refresh_donation_status,
    utc_datetime,
)

router = APIRouter(prefix="/api/requests", tags=["donation requests"])
REQUESTABLE_STATUSES = [
    DonationStatus.available.value,
    DonationStatus.requested.value,
    DonationStatus.accepted.value,
    DonationStatus.pickup_scheduled.value,
    DonationStatus.picked_up.value,
]


def _request_query():
    return select(DonationRequest).options(
        selectinload(DonationRequest.donation)
        .selectinload(FoodDonation.donor)
        .selectinload(User.donor_profile),
        selectinload(DonationRequest.recipient).selectinload(User.ngo_profile),
        selectinload(DonationRequest.pickup),
    )


def _check_request_access(request: DonationRequest, user: User):
    if user.role == UserRole.donor.value and request.donation.donor_id != user.id:
        raise HTTPException(status_code=403, detail="You can only manage requests for your donations")
    if user.role == UserRole.recipient.value and request.recipient_id != user.id:
        raise HTTPException(status_code=403, detail="You can only view your organization's requests")


def _get_locked_request(request_id: int, db: Session) -> DonationRequest:
    request = db.scalar(
        _request_query()
        .where(DonationRequest.id == request_id)
        .with_for_update()
    )
    if request is None:
        raise HTTPException(status_code=404, detail="Donation request not found")
    return request


@router.get("", response_model=list[DonationRequestResponse])
def list_requests(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = _request_query().order_by(DonationRequest.created_at.desc())
    if user.role == UserRole.recipient.value:
        query = query.where(DonationRequest.recipient_id == user.id)
    elif user.role == UserRole.donor.value:
        query = query.join(FoodDonation).where(FoodDonation.donor_id == user.id)
    return [donation_request_response(item) for item in db.scalars(query.limit(100)).all()]


@router.post("", response_model=DonationRequestResponse, status_code=status.HTTP_201_CREATED)
def create_request(
    payload: DonationRequestCreate,
    user: User = Depends(require_roles(UserRole.recipient)),
    db: Session = Depends(get_db),
):
    donation = db.scalar(
        select(FoodDonation)
        .where(FoodDonation.id == payload.donation_id)
        .with_for_update()
    )
    if donation is None:
        raise HTTPException(status_code=404, detail="Donation not found")
    if (
        donation.expires_at
        and utc_datetime(donation.expires_at) <= datetime.now(timezone.utc)
    ):
        donation.status = DonationStatus.expired.value
        db.commit()
        raise HTTPException(status_code=409, detail="This donation has expired")
    if donation.status not in REQUESTABLE_STATUSES:
        raise HTTPException(status_code=409, detail="This donation is no longer available")
    if (
        payload.preferred_pickup_at
        and donation.expires_at
        and utc_datetime(payload.preferred_pickup_at) >= utc_datetime(donation.expires_at)
    ):
        raise HTTPException(status_code=422, detail="Preferred pickup must be before the food expiry time")

    duplicate = db.scalar(
        select(DonationRequest.id).where(
            DonationRequest.donation_id == donation.id,
            DonationRequest.recipient_id == user.id,
            DonationRequest.status.in_([
                RequestStatus.pending.value,
                RequestStatus.accepted.value,
                RequestStatus.pickup_scheduled.value,
                RequestStatus.picked_up.value,
                RequestStatus.delivered.value,
            ]),
        )
    )
    if duplicate is not None:
        raise HTTPException(status_code=409, detail="Your organization already has an active request for this donation")

    result = db.execute(
        update(FoodDonation)
        .where(
            FoodDonation.id == donation.id,
            FoodDonation.status.in_(REQUESTABLE_STATUSES),
            FoodDonation.available_quantity >= payload.requested_quantity,
        )
        .values(available_quantity=FoodDonation.available_quantity - payload.requested_quantity)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        raise HTTPException(status_code=409, detail="The requested quantity is no longer available")

    request = DonationRequest(
        donation_id=donation.id,
        recipient_id=user.id,
        message=payload.message.strip(),
        requested_quantity=payload.requested_quantity,
        meals_required=payload.meals_required,
        pickup_preference=payload.pickup_preference.strip(),
        preferred_pickup_at=payload.preferred_pickup_at,
        status=RequestStatus.pending.value,
    )
    db.add(request)
    db.flush()
    refresh_donation_status(db, donation)
    record_history(
        db,
        donation.id,
        user.id,
        "request_submitted",
        f"{payload.requested_quantity} {donation.quantity_unit} requested by {user.full_name}",
    )
    db.add(Notification(
        user_id=donation.donor_id,
        title="New food request",
        message=f"{user.full_name} requested {payload.requested_quantity} {donation.quantity_unit} of {donation.title}.",
        category="request",
        dedup_key=f"request-created:{request.id}",
    ))
    db.commit()
    saved = db.scalar(_request_query().where(DonationRequest.id == request.id))
    return donation_request_response(saved)


@router.patch("/{request_id}/decision", response_model=DonationRequestResponse)
def decide_request(
    request_id: int,
    payload: RequestDecision,
    user: User = Depends(require_roles(UserRole.donor, UserRole.admin)),
    db: Session = Depends(get_db),
):
    request = _get_locked_request(request_id, db)
    _check_request_access(request, user)
    donation = db.scalar(
        select(FoodDonation).where(FoodDonation.id == request.donation_id).with_for_update()
    )
    if request.status != RequestStatus.pending.value:
        raise HTTPException(status_code=409, detail="This request has already been processed")
    if donation.status == DonationStatus.cancelled.value:
        raise HTTPException(status_code=409, detail="The donation has been cancelled")
    if (
        payload.decision == RequestStatus.accepted.value
        and donation.expires_at
        and utc_datetime(donation.expires_at) <= datetime.now(timezone.utc)
    ):
        raise HTTPException(status_code=409, detail="Expired food cannot be accepted")

    if payload.decision == RequestStatus.rejected.value:
        db.execute(
            update(FoodDonation)
            .where(FoodDonation.id == donation.id)
            .values(available_quantity=FoodDonation.available_quantity + request.requested_quantity)
        )
        db.refresh(donation)
        request.status = RequestStatus.rejected.value
        action = "request_rejected"
        title = "Food request declined"
        message = f"Your request for {donation.title} was declined. The quantity is available to other organizations."
    else:
        request.status = RequestStatus.accepted.value
        action = "request_accepted"
        title = "Food request accepted"
        message = f"Your request for {donation.title} was accepted."

    db.flush()
    refresh_donation_status(db, donation)
    record_history(db, donation.id, user.id, action, f"Request #{request.id} {payload.decision}")
    db.add(Notification(
        user_id=request.recipient_id,
        title=title,
        message=message,
        category="request",
        dedup_key=f"request-{payload.decision}:{request.id}",
    ))
    db.commit()
    saved = db.scalar(_request_query().where(DonationRequest.id == request.id))
    return donation_request_response(saved)


@router.patch("/{request_id}/schedule", response_model=DonationRequestResponse)
def schedule_pickup(
    request_id: int,
    payload: PickupSchedule,
    user: User = Depends(require_roles(UserRole.donor, UserRole.admin)),
    db: Session = Depends(get_db),
):
    request = _get_locked_request(request_id, db)
    _check_request_access(request, user)
    if request.status != RequestStatus.accepted.value:
        raise HTTPException(status_code=409, detail="Only accepted requests can be scheduled")
    if (
        request.donation.expires_at
        and utc_datetime(payload.scheduled_at) >= utc_datetime(request.donation.expires_at)
    ):
        raise HTTPException(status_code=422, detail="Pickup must be scheduled before the food expiry time")
    delivery = db.scalar(
        select(PickupDelivery).where(PickupDelivery.request_id == request.id).with_for_update()
    )
    if delivery is None:
        delivery = PickupDelivery(request_id=request.id)
        db.add(delivery)
    delivery.scheduled_at = payload.scheduled_at
    delivery.notes = payload.notes.strip()
    request.status = RequestStatus.pickup_scheduled.value
    db.flush()
    donation = db.scalar(
        select(FoodDonation).where(FoodDonation.id == request.donation_id).with_for_update()
    )
    refresh_donation_status(db, donation)
    record_history(db, donation.id, user.id, "pickup_scheduled", f"Pickup scheduled for {payload.scheduled_at.isoformat()}")
    db.add(Notification(
        user_id=request.recipient_id,
        title="Pickup scheduled",
        message=f"Pickup for {donation.title} is scheduled for {payload.scheduled_at.strftime('%b %d at %H:%M UTC')}.",
        category="pickup",
        dedup_key=f"pickup-scheduled:{request.id}",
    ))
    db.commit()
    saved = db.scalar(_request_query().where(DonationRequest.id == request.id))
    return donation_request_response(saved)


@router.patch("/{request_id}/progress", response_model=DonationRequestResponse)
def progress_request(
    request_id: int,
    payload: RequestProgress,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role not in {UserRole.donor.value, UserRole.recipient.value, UserRole.admin.value}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    request = _get_locked_request(request_id, db)
    _check_request_access(request, user)
    required_current = {
        RequestStatus.picked_up.value: RequestStatus.pickup_scheduled.value,
        RequestStatus.delivered.value: RequestStatus.picked_up.value,
    }[payload.status]
    if request.status != required_current:
        raise HTTPException(status_code=409, detail=f"Request must be {required_current} before it can be {payload.status}")

    request.status = payload.status
    delivery = db.scalar(
        select(PickupDelivery).where(PickupDelivery.request_id == request.id).with_for_update()
    )
    if delivery is None:
        delivery = PickupDelivery(request_id=request.id)
        db.add(delivery)
    if payload.status == RequestStatus.picked_up.value:
        delivery.collected_at = datetime.now(timezone.utc)
        delivery.quantity_collected = request.requested_quantity
        delivery.pickup_confirmed = True
    if delivery and payload.status == RequestStatus.delivered.value:
        delivery.completed_at = datetime.now(timezone.utc)
        delivery.quantity_delivered = request.requested_quantity
        delivery.recipient_confirmed = True
    db.flush()
    donation = db.scalar(
        select(FoodDonation).where(FoodDonation.id == request.donation_id).with_for_update()
    )
    refresh_donation_status(db, donation)
    record_history(db, donation.id, user.id, payload.status, f"Request #{request.id} marked {payload.status}")
    other_user_id = request.recipient_id if user.id == donation.donor_id else donation.donor_id
    db.add(Notification(
        user_id=other_user_id,
        title="Donation status updated",
        message=f"{donation.title} has been marked {payload.status.replace('_', ' ')}.",
        category="tracking",
        dedup_key=f"request-{payload.status}:{request.id}",
    ))
    db.commit()
    saved = db.scalar(_request_query().where(DonationRequest.id == request.id))
    return donation_request_response(saved)


@router.patch("/{request_id}/tracking", response_model=DonationRequestResponse)
def update_tracking(
    request_id: int,
    payload: TrackingUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role not in {UserRole.donor.value, UserRole.recipient.value, UserRole.admin.value}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    request = _get_locked_request(request_id, db)
    _check_request_access(request, user)
    delivery = db.scalar(
        select(PickupDelivery).where(PickupDelivery.request_id == request.id).with_for_update()
    )
    if delivery is None:
        delivery = PickupDelivery(request_id=request.id)
        db.add(delivery)

    expected = {
        "pickup_initiated": RequestStatus.accepted.value,
        "picked_up": RequestStatus.pickup_scheduled.value,
        "delivery_initiated": RequestStatus.picked_up.value,
        "delivered": RequestStatus.picked_up.value,
    }
    if request.status != expected[payload.stage]:
        raise HTTPException(status_code=409, detail=f"Invalid tracking transition from {request.status}")
    if payload.stage in {"picked_up", "delivered"}:
        quantity = payload.quantity_delivered if payload.stage == "delivered" else payload.quantity_collected
        if quantity is not None and quantity > request.requested_quantity:
            raise HTTPException(status_code=422, detail="Collected or delivered quantity cannot exceed the reserved quantity")

    now = datetime.now(timezone.utc)
    if payload.scheduled_at is not None:
        delivery.scheduled_at = payload.scheduled_at
    if payload.pickup_address is not None:
        delivery.pickup_address = payload.pickup_address.strip()
    delivery.contact_name = payload.contact_name.strip() if payload.contact_name is not None else delivery.contact_name
    delivery.contact_phone = payload.contact_phone.strip() if payload.contact_phone is not None else delivery.contact_phone
    delivery.notes = payload.notes.strip()
    if payload.stage == "pickup_initiated":
        delivery.pickup_confirmed = payload.pickup_confirmed
    elif payload.stage == "picked_up":
        delivery.collected_at = now
        delivery.quantity_collected = payload.quantity_collected or request.requested_quantity
        delivery.pickup_confirmed = payload.pickup_confirmed
        request.status = RequestStatus.picked_up.value
    elif payload.stage == "delivery_initiated":
        delivery.delivery_initiated_at = now
    elif payload.stage == "delivered":
        delivery.completed_at = now
        delivery.quantity_delivered = payload.quantity_delivered or request.requested_quantity
        delivery.recipient_confirmed = payload.recipient_confirmed
        delivery.delivery_confirmation = payload.delivery_confirmation.strip()
        request.status = RequestStatus.delivered.value

    db.flush()
    donation = db.scalar(select(FoodDonation).where(FoodDonation.id == request.donation_id).with_for_update())
    refresh_donation_status(db, donation)
    record_history(db, donation.id, user.id, payload.stage, f"Tracking stage: {payload.stage}")
    db.add(Notification(
        user_id=request.recipient_id if user.id == donation.donor_id else donation.donor_id,
        title="Donation tracking updated",
        message=f"{donation.title} progressed to {payload.stage.replace('_', ' ')}.",
        category="tracking",
    ))
    db.commit()
    saved = db.scalar(_request_query().where(DonationRequest.id == request.id))
    return donation_request_response(saved)
