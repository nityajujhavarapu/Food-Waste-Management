from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user, require_roles
from app.database import get_db
from app.models import FoodDonation, NGOProfile, User, UserRole
from app.schemas import DonationMatchResponse, NGOMatchResponse
from app.services.expiry import expire_donations
from app.services.matching import expiry_level, score_ngos

router = APIRouter(prefix="/api/matching", tags=["food matching"])


@router.get("/donation/{donation_id}", response_model=list[NGOMatchResponse])
def recommend_ngos(
    donation_id: int,
    user: User = Depends(require_roles(UserRole.donor, UserRole.admin)),
    db: Session = Depends(get_db),
):
    expire_donations(db)
    donation = db.scalar(
        select(FoodDonation)
        .options(
            selectinload(FoodDonation.donor).selectinload(User.donor_profile)
        )
        .where(FoodDonation.id == donation_id)
    )
    if donation is None:
        raise HTTPException(status_code=404, detail="Donation not found")
    if user.role == UserRole.donor.value and donation.donor_id != user.id:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return score_ngos(db, donation)


@router.get("/recommendations", response_model=list[DonationMatchResponse])
def recipient_recommendations(
    user: User = Depends(require_roles(UserRole.recipient)),
    db: Session = Depends(get_db),
):
    expire_donations(db)
    donations = db.scalars(
        select(FoodDonation)
        .options(selectinload(FoodDonation.donor).selectinload(User.donor_profile))
        .where(FoodDonation.status.in_(["available", "requested", "accepted"]), FoodDonation.available_quantity > 0)
        .order_by(FoodDonation.expires_at.asc())
        .limit(100)
    ).all()
    results = []
    for donation in donations:
        matches = score_ngos(db, donation)
        own_match = next((match for match in matches if match["ngo_id"] == user.id), None)
        if own_match:
            results.append({
                "donation_id": donation.id,
                "title": donation.title,
                "category": donation.category,
                "available_quantity": donation.available_quantity,
                "quantity_unit": donation.quantity_unit,
                "expires_at": donation.expires_at,
                "expiry_level": expiry_level(donation),
                "pickup_address": donation.pickup_address,
                "matches": [own_match],
            })
    return sorted(results, key=lambda item: item["matches"][0]["overall_score"], reverse=True)
