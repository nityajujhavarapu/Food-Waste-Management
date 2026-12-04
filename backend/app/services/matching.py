from datetime import datetime, timezone
from decimal import Decimal
from math import atan2, cos, radians, sin, sqrt

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import FoodDonation, NGOProfile, User


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius_km = 6371.0
    d_lat = radians(lat2 - lat1)
    d_lon = radians(lon2 - lon1)
    a = sin(d_lat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lon / 2) ** 2
    return radius_km * 2 * atan2(sqrt(a), sqrt(max(0.0, 1 - a)))


def utc_datetime(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def expiry_level(donation: FoodDonation, now: datetime | None = None) -> str:
    if not donation.expires_at:
        return "warning"
    now = now or datetime.now(timezone.utc)
    remaining = (utc_datetime(donation.expires_at) - now).total_seconds() / 3600
    if remaining <= 0:
        return "expired"
    if remaining < 6:
        return "critical"
    if remaining < 12:
        return "urgent"
    if remaining < 24:
        return "warning"
    return "normal"


def _expiry_score(donation: FoodDonation, now: datetime) -> float:
    if not donation.expires_at:
        return 50.0
    remaining_hours = (utc_datetime(donation.expires_at) - now).total_seconds() / 3600
    if remaining_hours <= 0:
        return 0.0
    return round(max(0.0, min(100.0, 100.0 * (1 - remaining_hours / 48))), 2)


def _distance_score(distance_km: float | None) -> float:
    if distance_km is None:
        return 50.0
    if distance_km <= 5:
        return 100.0
    if distance_km >= 100:
        return 0.0
    return round(max(0.0, 100.0 * (1 - distance_km / 100)), 2)


def _quantity_score(available: Decimal, requirement: Decimal) -> float:
    if available <= 0:
        return 0.0
    target = requirement if requirement > 0 else available
    if target <= available:
        ratio = float(target / available)
        return round(100.0 * min(1.0, ratio), 2)
    return round(100.0 * float(available / target), 2)


def _category_score(donation: FoodDonation, profile: NGOProfile) -> float:
    score = 50.0
    preferences = {part.strip().lower() for part in (profile.required_categories or "").split(",") if part.strip()}
    category = (donation.category or "").strip().lower()
    if category and preferences:
        score = 100.0 if category in preferences else 20.0
    dietary = (profile.dietary_requirements or "any").lower()
    if dietary != "any":
        if donation.dietary_type.lower() == dietary:
            score = min(100.0, score + 35)
        else:
            score = 0.0
    elif donation.dietary_type:
        score = min(100.0, score + 20)
    return round(score, 2)


def _pickup_score(profile: NGOProfile, donation: FoodDonation, now: datetime) -> float:
    if not donation.expires_at:
        return 50.0
    remaining_hours = (utc_datetime(donation.expires_at) - now).total_seconds() / 3600
    if remaining_hours <= 0:
        return 0.0
    window = max(1, profile.pickup_window_hours)
    if window <= remaining_hours:
        return 100.0
    return round(max(0.0, 100.0 * remaining_hours / window), 2)


def score_ngos(db: Session, donation: FoodDonation) -> list[dict]:
    from sqlalchemy import select

    ngos = db.scalars(
        select(User).join(NGOProfile, NGOProfile.user_id == User.id).where(User.role == "recipient", User.is_active.is_(True))
    ).all()
    now = datetime.now(timezone.utc)
    if expiry_level(donation, now) == "expired" or Decimal(str(donation.available_quantity)) <= 0:
        return []

    donor_profile = donation.donor.donor_profile
    available = Decimal(str(donation.available_quantity))
    results = []
    for ngo in ngos:
        profile = ngo.ngo_profile
        distance = None
        if donor_profile and profile and donor_profile.latitude is not None and profile.latitude is not None:
            distance = haversine_km(donor_profile.latitude, donor_profile.longitude, profile.latitude, profile.longitude)
        distance_score = _distance_score(distance)
        quantity_score = _quantity_score(available, Decimal(str(profile.quantity_requirement)))
        factors = {
            "expiry": _expiry_score(donation, now),
            "distance": distance_score,
            "quantity": quantity_score,
            "category": _category_score(donation, profile),
            "pickup": _pickup_score(profile, donation, now),
        }
        overall = (
            factors["expiry"] * settings.expiry_weight
            + factors["distance"] * settings.distance_weight
            + factors["quantity"] * settings.quantity_weight
            + factors["category"] * settings.category_weight
            + factors["pickup"] * settings.pickup_weight
        )
        overall = round(max(0.0, min(100.0, overall)), 2)
        parts = []
        if factors["distance"] >= 80:
            parts.append("located nearby")
        if factors["quantity"] >= 80:
            parts.append("quantity requirements are compatible")
        if factors["category"] >= 80:
            parts.append("food category or dietary needs match")
        if factors["expiry"] >= 60:
            parts.append("the donation needs prompt collection")
        if factors["pickup"] >= 80:
            parts.append("its pickup window is suitable")
        explanation = "Recommended because " + ", ".join(parts) + "." if parts else "A general recommendation based on the available capacity and safety window."
        results.append({
            "ngo_id": ngo.id,
            "ngo_name": ngo.full_name,
            "organization_name": profile.organization_name,
            "organization_location": profile.address,
            "distance_km": round(distance, 1) if distance is not None else None,
            "requested_quantity": available if profile.quantity_requirement <= 0 else min(available, Decimal(str(profile.quantity_requirement))),
            "quantity_unit": donation.quantity_unit,
            "factor_scores": factors,
            "overall_score": overall,
            "explanation": explanation,
        })
    return sorted(results, key=lambda item: item["overall_score"], reverse=True)
