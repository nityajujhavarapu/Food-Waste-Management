import enum
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class UserRole(str, enum.Enum):
    donor = "donor"
    recipient = "recipient"
    admin = "admin"


class DonationStatus(str, enum.Enum):
    available = "available"
    requested = "requested"
    accepted = "accepted"
    pickup_scheduled = "pickup_scheduled"
    picked_up = "picked_up"
    delivered = "delivered"
    expired = "expired"
    cancelled = "cancelled"


class RequestStatus(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    rejected = "rejected"
    pickup_scheduled = "pickup_scheduled"
    picked_up = "picked_up"
    delivered = "delivered"
    cancelled = "cancelled"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(40), default="")
    role: Mapped[str] = mapped_column(String(24), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    donor_profile: Mapped["DonorProfile | None"] = relationship(back_populates="user", uselist=False)
    ngo_profile: Mapped["NGOProfile | None"] = relationship(back_populates="user", uselist=False)
    donations: Mapped[list["FoodDonation"]] = relationship(back_populates="donor")
    requests: Mapped[list["DonationRequest"]] = relationship(back_populates="recipient")


class DonorProfile(Base):
    __tablename__ = "donor_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    organization_name: Mapped[str] = mapped_column(String(160))
    organization_type: Mapped[str] = mapped_column(String(60))
    address: Mapped[str] = mapped_column(String(300))
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    user: Mapped[User] = relationship(back_populates="donor_profile")


class NGOProfile(Base):
    __tablename__ = "ngo_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    organization_name: Mapped[str] = mapped_column(String(160))
    organization_type: Mapped[str] = mapped_column(String(80))
    address: Mapped[str] = mapped_column(String(300))
    service_area: Mapped[str] = mapped_column(String(160), default="")
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    required_categories: Mapped[str] = mapped_column(Text, default="", server_default="")
    dietary_requirements: Mapped[str] = mapped_column(String(24), default="any", server_default="any")
    quantity_requirement: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("0"), server_default="0")
    pickup_window_hours: Mapped[int] = mapped_column(Integer, default=24, server_default="24")
    user: Mapped[User] = relationship(back_populates="ngo_profile")


class FoodDonation(Base):
    __tablename__ = "food_donations"

    id: Mapped[int] = mapped_column(primary_key=True)
    donor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    quantity_total: Mapped[float] = mapped_column("quantity_kg", Float)
    available_quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("0"), server_default="0")
    quantity_unit: Mapped[str] = mapped_column(String(24), default="kg", server_default="kg")
    category: Mapped[str] = mapped_column("food_type", String(80))
    prepared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column("best_before", DateTime(timezone=True), nullable=True, index=True)
    pickup_address: Mapped[str] = mapped_column(String(300))
    storage_requirements: Mapped[str] = mapped_column(Text, default="", server_default="")
    additional_instructions: Mapped[str] = mapped_column(Text, default="", server_default="")
    dietary_type: Mapped[str] = mapped_column(String(24), default="vegetarian", server_default="vegetarian")
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default=DonationStatus.available.value, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    donor: Mapped[User] = relationship(back_populates="donations")
    requests: Mapped[list["DonationRequest"]] = relationship(back_populates="donation")


class DonationRequest(Base):
    __tablename__ = "donation_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    donation_id: Mapped[int] = mapped_column(ForeignKey("food_donations.id", ondelete="CASCADE"), index=True)
    recipient_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    message: Mapped[str] = mapped_column(Text, default="")
    requested_quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("0"), server_default="0")
    meals_required: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    pickup_preference: Mapped[str] = mapped_column(String(300), default="", server_default="")
    preferred_pickup_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default=RequestStatus.pending.value)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    donation: Mapped[FoodDonation] = relationship(back_populates="requests")
    recipient: Mapped[User] = relationship(back_populates="requests")
    pickup: Mapped["PickupDelivery | None"] = relationship(back_populates="request", uselist=False)


class PickupDelivery(Base):
    __tablename__ = "pickup_deliveries"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("donation_requests.id", ondelete="CASCADE"), unique=True)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    pickup_address: Mapped[str] = mapped_column(String(300), default="", server_default="")
    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivery_initiated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    quantity_collected: Mapped[Decimal | None] = mapped_column(Numeric(12, 3), nullable=True)
    quantity_delivered: Mapped[Decimal | None] = mapped_column(Numeric(12, 3), nullable=True)
    pickup_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    recipient_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    delivery_confirmation: Mapped[str] = mapped_column(String(255), default="", server_default="")
    contact_name: Mapped[str] = mapped_column(String(120), default="", server_default="")
    contact_phone: Mapped[str] = mapped_column(String(40), default="", server_default="")
    delivery_partner: Mapped[str] = mapped_column(String(120), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    request: Mapped[DonationRequest] = relationship(back_populates="pickup")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    message: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    category: Mapped[str] = mapped_column(String(40), default="general", server_default="general", index=True)
    dedup_key: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DonationHistory(Base):
    __tablename__ = "donation_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    donation_id: Mapped[int] = mapped_column(ForeignKey("food_donations.id", ondelete="CASCADE"), index=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    action: Mapped[str] = mapped_column(String(80))
    details: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
