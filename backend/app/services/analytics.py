from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    DonationRequest,
    DonationStatus,
    FoodDonation,
    PickupDelivery,
    RequestStatus,
    User,
)


ACTIVE_REQUEST_STATUSES = {
    RequestStatus.pending.value,
    RequestStatus.accepted.value,
    RequestStatus.pickup_scheduled.value,
    RequestStatus.picked_up.value,
}


def _add_quantities(rows: list[dict]) -> list[dict]:
    totals = {}
    for row in rows:
        unit = (row["unit"] or "unspecified").strip().lower()
        metric = row["metric"]
        quantity = Decimal(str(row["quantity"] or 0))
        totals.setdefault(unit, {
            "quantity_unit": unit,
            "available_quantity": Decimal("0"),
            "reserved_quantity": Decimal("0"),
            "requested_quantity": Decimal("0"),
            "collected_quantity": Decimal("0"),
            "delivered_quantity": Decimal("0"),
        })
        totals[unit][metric] += quantity
    return [totals[unit] for unit in sorted(totals)]


def dashboard_quantity_metrics(db: Session, user: User) -> list[dict]:
    donation_query = select(FoodDonation).options(selectinload(FoodDonation.requests))
    request_query = select(DonationRequest).options(
        selectinload(DonationRequest.donation),
        selectinload(DonationRequest.pickup),
    )
    if user.role == "donor":
        donation_query = donation_query.where(FoodDonation.donor_id == user.id)
        request_query = request_query.join(FoodDonation).where(FoodDonation.donor_id == user.id)
    elif user.role == "recipient":
        request_query = request_query.where(DonationRequest.recipient_id == user.id)
        donation_query = donation_query.where(FoodDonation.status.in_([
            DonationStatus.available.value,
            DonationStatus.requested.value,
            DonationStatus.accepted.value,
            DonationStatus.pickup_scheduled.value,
            DonationStatus.picked_up.value,
        ]))
    else:
        donation_query = donation_query.where(FoodDonation.status.in_([
            DonationStatus.available.value,
            DonationStatus.requested.value,
            DonationStatus.accepted.value,
            DonationStatus.pickup_scheduled.value,
            DonationStatus.picked_up.value,
        ]))

    rows = []
    for donation in db.scalars(donation_query).all():
        if donation.available_quantity is not None:
            rows.append({
                "unit": donation.quantity_unit,
                "metric": "available_quantity",
                "quantity": donation.available_quantity,
            })

    for request in db.scalars(request_query).all():
        unit = request.donation.quantity_unit
        rows.append({
            "unit": unit,
            "metric": "requested_quantity",
            "quantity": request.requested_quantity,
        })
        if request.status in ACTIVE_REQUEST_STATUSES:
            rows.append({
                "unit": unit,
                "metric": "reserved_quantity",
                "quantity": request.requested_quantity,
            })
        pickup = request.pickup
        if pickup:
            if pickup.quantity_collected is not None:
                rows.append({
                    "unit": unit,
                    "metric": "collected_quantity",
                    "quantity": pickup.quantity_collected,
                })
            elif request.status in {RequestStatus.picked_up.value, RequestStatus.delivered.value}:
                rows.append({
                    "unit": unit,
                    "metric": "collected_quantity",
                    "quantity": request.requested_quantity,
                })
            if pickup.quantity_delivered is not None:
                rows.append({
                    "unit": unit,
                    "metric": "delivered_quantity",
                    "quantity": pickup.quantity_delivered,
                })
            elif request.status == RequestStatus.delivered.value:
                rows.append({
                    "unit": unit,
                    "metric": "delivered_quantity",
                    "quantity": request.requested_quantity,
                })
    return _add_quantities(rows)
