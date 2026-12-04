from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import DonationStatus, FoodDonation
from app.models import DonationRequest, RequestStatus
from app.services.matching import expiry_level, utc_datetime
from app.services.notifications import add_notification


def expire_donations(db: Session) -> int:
    now = datetime.now(timezone.utc)
    donations = db.scalars(
        select(FoodDonation).where(
            FoodDonation.status.not_in([
                DonationStatus.expired.value,
                DonationStatus.cancelled.value,
                DonationStatus.delivered.value,
            ]),
            FoodDonation.available_quantity > 0,
        )
    ).all()
    changed = 0
    for donation in donations:
        level = expiry_level(donation, now)
        if level == "expired":
            donation.status = DonationStatus.expired.value
            donation.available_quantity = 0
            active_requests = db.scalars(
                select(DonationRequest).where(
                    DonationRequest.donation_id == donation.id,
                    DonationRequest.status.in_([
                        RequestStatus.pending.value,
                        RequestStatus.accepted.value,
                        RequestStatus.pickup_scheduled.value,
                        RequestStatus.picked_up.value,
                    ]),
                )
            ).all()
            for request in active_requests:
                request.status = RequestStatus.cancelled.value
                add_notification(
                    db,
                    request.recipient_id,
                    "Donation expired",
                    f"{donation.title} expired before the request could be completed.",
                    "expiry",
                    f"request-expired:{request.id}",
                )
            add_notification(
                db,
                donation.donor_id,
                "Donation expired",
                f"{donation.title} expired and is no longer available.",
                "expiry",
                f"expired:{donation.id}",
            )
            changed += 1
        elif level in {"critical", "urgent", "warning"}:
            add_notification(
                db,
                donation.donor_id,
                "Donation approaching expiry",
                f"{donation.title} is in the {level} expiry window.",
                "expiry",
                f"{level}:{donation.id}",
            )
    db.commit()
    return changed
