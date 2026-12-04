from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import (
    DonationStatus,
    DonorProfile,
    FoodDonation,
    NGOProfile,
    Notification,
    User,
    DonationRequest,
    PickupDelivery,
    RequestStatus,
)
from app.services.expiry import expire_donations
from app.services.matching import _category_score, _distance_score, _expiry_score, _quantity_score, haversine_km
from app.services.notifications import add_notification
from app.services.analytics import dashboard_quantity_metrics


def db_session(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path/'prompt3.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_haversine_and_distance_scores():
    distance = haversine_km(12.9716, 77.5946, 12.975, 77.600)
    assert 0 < distance < 1
    assert _distance_score(2) == 100
    assert _distance_score(100) == 0
    assert _distance_score(None) == 50


def test_expiry_quantity_and_category_scores():
    now = datetime.now(timezone.utc)
    donation = FoodDonation(
        title="Rice",
        description="",
        quantity_total=10,
        available_quantity=Decimal("10"),
        quantity_unit="kg",
        category="grains",
        dietary_type="vegetarian",
        prepared_at=now - timedelta(hours=2),
        expires_at=now + timedelta(hours=5),
        pickup_address="Test",
    )
    urgent = _expiry_score(donation, now)
    donation.expires_at = now + timedelta(hours=40)
    safe = _expiry_score(donation, now)
    assert urgent > safe
    assert _quantity_score(Decimal("10"), Decimal("10")) == 100
    assert _quantity_score(Decimal("2"), Decimal("10")) == 20

    profile = NGOProfile(
        organization_name="Test NGO",
        organization_type="NGO",
        address="Test",
        required_categories="grains,produce",
        dietary_requirements="vegetarian",
    )
    assert _category_score(donation, profile) >= 100


def test_expired_donation_status_and_notification(tmp_path):
    db = db_session(tmp_path)
    donor = User(email="donor@test.com", password_hash="x", full_name="Donor", role="donor")
    db.add(donor)
    db.flush()
    db.add(DonorProfile(user_id=donor.id, organization_name="Donor", organization_type="restaurant", address="Test"))
    donation = FoodDonation(
        donor_id=donor.id,
        title="Expired food",
        description="",
        quantity_total=3,
        available_quantity=Decimal("3"),
        quantity_unit="kg",
        category="grains",
        prepared_at=datetime.now(timezone.utc) - timedelta(hours=30),
        expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
        pickup_address="Test",
        status=DonationStatus.available.value,
    )
    db.add(donation)
    db.commit()
    assert expire_donations(db) == 1
    assert donation.status == DonationStatus.expired.value
    assert db.query(Notification).filter(Notification.category == "expiry").count() == 1


def test_notification_deduplication_and_read(tmp_path):
    db = db_session(tmp_path)
    user = User(email="ngo@test.com", password_hash="x", full_name="NGO", role="recipient")
    db.add(user)
    db.commit()
    first = add_notification(db, user.id, "Update", "Message", "request", "request:1")
    second = add_notification(db, user.id, "Update", "Message", "request", "request:1")
    db.commit()
    assert first is not None
    assert second is None
    first.is_read = True
    db.commit()
    assert first.is_read is True


def test_quantity_analytics_do_not_double_count(tmp_path):
    db = db_session(tmp_path)
    donor = User(email="analytics-donor@test.com", password_hash="x", full_name="Analytics Donor", role="donor")
    ngo = User(email="analytics-ngo@test.com", password_hash="x", full_name="Analytics NGO", role="recipient")
    db.add_all([donor, ngo])
    db.flush()
    db.add(DonorProfile(user_id=donor.id, organization_name="Analytics Donor", organization_type="restaurant", address="Test"))
    donation = FoodDonation(
        donor_id=donor.id,
        title="Analytics food",
        description="",
        quantity_total=10,
        available_quantity=Decimal("5"),
        quantity_unit="kg",
        category="grains",
        prepared_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=48),
        pickup_address="Test",
        status=DonationStatus.accepted.value,
    )
    db.add(donation)
    db.flush()
    accepted = DonationRequest(
        donation_id=donation.id,
        recipient_id=ngo.id,
        requested_quantity=Decimal("3"),
        meals_required=6,
        status=RequestStatus.accepted.value,
    )
    delivered = DonationRequest(
        donation_id=donation.id,
        recipient_id=ngo.id,
        requested_quantity=Decimal("2"),
        meals_required=4,
        status=RequestStatus.delivered.value,
    )
    db.add_all([accepted, delivered])
    db.flush()
    db.add(PickupDelivery(
        request_id=delivered.id,
        quantity_collected=Decimal("1.5"),
        quantity_delivered=Decimal("1.5"),
        completed_at=datetime.now(timezone.utc),
    ))
    db.commit()

    breakdown = dashboard_quantity_metrics(db, donor)
    row = next(item for item in breakdown if item["quantity_unit"] == "kg")
    assert row["available_quantity"] == Decimal("5")
    assert row["reserved_quantity"] == Decimal("3")
    assert row["requested_quantity"] == Decimal("5")
    assert row["collected_quantity"] == Decimal("1.5")
    assert row["delivered_quantity"] == Decimal("1.5")
