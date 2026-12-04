from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class Role(str, Enum):
    donor = "donor"
    recipient = "recipient"


class DietaryType(str, Enum):
    vegetarian = "vegetarian"
    non_vegetarian = "non_vegetarian"


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(default="", max_length=40)
    role: Role
    organization_name: str = Field(min_length=2, max_length=160)
    organization_type: str = Field(min_length=2, max_length=80)
    address: str = Field(min_length=4, max_length=300)
    service_area: str = Field(default="", max_length=160)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    required_categories: str = Field(default="", max_length=1000)
    dietary_requirements: str = Field(default="any", max_length=24)
    quantity_requirement: Decimal = Field(default=Decimal("0"), ge=0, le=100000)
    pickup_window_hours: int = Field(default=24, ge=1, le=168)

    @model_validator(mode="after")
    def require_recipient_service_area(self):
        if self.role == Role.recipient and not self.service_area.strip():
            raise ValueError("Service area is required for recipient organizations")
        return self


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(default="", max_length=40)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    address: str | None = Field(default=None, max_length=300)
    required_categories: str | None = Field(default=None, max_length=1000)
    dietary_requirements: str | None = Field(default=None, max_length=24)
    quantity_requirement: Decimal | None = Field(default=None, ge=0, le=100000)
    pickup_window_hours: int | None = Field(default=None, ge=1, le=168)


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    phone: str
    role: str
    organization_name: str | None = None
    organization_type: str | None = None
    address: str | None = None
    service_area: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    required_categories: str | None = None
    dietary_requirements: str | None = None
    quantity_requirement: Decimal | None = None
    pickup_window_hours: int | None = None

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class QuantityBreakdown(BaseModel):
    quantity_unit: str
    available_quantity: Decimal
    reserved_quantity: Decimal
    requested_quantity: Decimal
    collected_quantity: Decimal
    delivered_quantity: Decimal


class DashboardStats(BaseModel):
    donations: int
    available: int
    requests: int
    completed: int
    people_served: int
    approaching_expiry: int = 0
    expired: int = 0
    active_pickups: int = 0
    recommendations: int = 0
    quantity_breakdown: list[QuantityBreakdown] = Field(default_factory=list)
    people_served_assumption: int = 4


def normalize_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class DonationCreate(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(default="", max_length=3000)
    category: str = Field(min_length=2, max_length=80)
    quantity_total: Decimal = Field(gt=0, le=100000, max_digits=12, decimal_places=3)
    quantity_unit: str = Field(min_length=1, max_length=24, pattern=r"^[a-zA-Z][a-zA-Z -]*$")
    prepared_at: datetime
    expires_at: datetime
    pickup_address: str = Field(min_length=4, max_length=300)
    storage_requirements: str = Field(default="", max_length=1000)
    dietary_type: DietaryType
    image_url: str | None = Field(default=None, max_length=500)
    additional_instructions: str = Field(default="", max_length=2000)

    @field_validator("prepared_at", "expires_at")
    @classmethod
    def normalize_times(cls, value):
        return normalize_datetime(value)

    @model_validator(mode="after")
    def validate_times(self):
        if self.prepared_at > datetime.now(timezone.utc):
            raise ValueError("Preparation time cannot be in the future")
        if self.expires_at <= self.prepared_at:
            raise ValueError("Expiry must be later than preparation")
        if self.expires_at <= datetime.now(timezone.utc):
            raise ValueError("Expiry must be in the future")
        return self


class DonationUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    description: str | None = Field(default=None, max_length=3000)
    category: str | None = Field(default=None, min_length=2, max_length=80)
    quantity_total: Decimal | None = Field(default=None, gt=0, le=100000, max_digits=12, decimal_places=3)
    quantity_unit: str | None = Field(default=None, min_length=1, max_length=24, pattern=r"^[a-zA-Z][a-zA-Z -]*$")
    prepared_at: datetime | None = None
    expires_at: datetime | None = None
    pickup_address: str | None = Field(default=None, min_length=4, max_length=300)
    storage_requirements: str | None = Field(default=None, max_length=1000)
    dietary_type: DietaryType | None = None
    image_url: str | None = Field(default=None, max_length=500)
    additional_instructions: str | None = Field(default=None, max_length=2000)

    @field_validator("prepared_at", "expires_at")
    @classmethod
    def normalize_times(cls, value):
        return normalize_datetime(value) if value else value

    @model_validator(mode="after")
    def validate_times(self):
        if self.prepared_at and self.prepared_at > datetime.now(timezone.utc):
            raise ValueError("Preparation time cannot be in the future")
        if self.prepared_at and self.expires_at and self.expires_at <= self.prepared_at:
            raise ValueError("Expiry must be later than preparation")
        return self


class DonationRequestSummary(BaseModel):
    id: int
    recipient_id: int
    recipient_name: str
    recipient_organization: str
    requested_quantity: Decimal
    meals_required: int
    pickup_preference: str
    preferred_pickup_at: datetime | None
    message: str
    status: str
    created_at: datetime
    scheduled_at: datetime | None = None


class DonationResponse(BaseModel):
    id: int
    donor_id: int
    title: str
    description: str
    category: str
    quantity_total: Decimal
    available_quantity: Decimal
    quantity_unit: str
    prepared_at: datetime | None
    expires_at: datetime | None
    pickup_address: str
    storage_requirements: str
    dietary_type: str
    image_url: str | None
    additional_instructions: str
    status: str
    created_at: datetime
    donor_name: str
    donor_organization: str
    requests: list[DonationRequestSummary] = Field(default_factory=list)


class DonationRequestCreate(BaseModel):
    donation_id: int
    requested_quantity: Decimal = Field(gt=0, le=100000, max_digits=12, decimal_places=3)
    meals_required: int = Field(ge=1, le=100000)
    pickup_preference: str = Field(min_length=2, max_length=300)
    preferred_pickup_at: datetime | None = None
    message: str = Field(default="", max_length=2000)

    @field_validator("preferred_pickup_at")
    @classmethod
    def normalize_pickup_time(cls, value):
        if value is None:
            return value
        value = normalize_datetime(value)
        if value <= datetime.now(timezone.utc):
            raise ValueError("Preferred pickup time must be in the future")
        return value


class DonationRequestResponse(BaseModel):
    id: int
    donation_id: int
    donation_title: str
    donor_id: int
    donor_name: str
    donor_organization: str
    recipient_id: int
    recipient_name: str
    recipient_organization: str
    requested_quantity: Decimal
    meals_required: int
    pickup_preference: str
    preferred_pickup_at: datetime | None
    message: str
    status: str
    created_at: datetime
    scheduled_at: datetime | None = None
    available_quantity: Decimal
    quantity_unit: str


class RequestDecision(BaseModel):
    decision: Literal["accepted", "rejected"]


class PickupSchedule(BaseModel):
    scheduled_at: datetime
    notes: str = Field(default="", max_length=1000)

    @field_validator("scheduled_at")
    @classmethod
    def require_future_schedule(cls, value):
        value = normalize_datetime(value)
        if value <= datetime.now(timezone.utc):
            raise ValueError("Pickup must be scheduled for a future time")
        return value


class RequestProgress(BaseModel):
    status: Literal["picked_up", "delivered"]


class NotificationResponse(BaseModel):
    id: int
    title: str
    message: str
    category: str
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TrackingUpdate(BaseModel):
    stage: Literal["pickup_initiated", "picked_up", "delivery_initiated", "delivered"]
    scheduled_at: datetime | None = None
    pickup_address: str | None = Field(default=None, max_length=300)
    contact_name: str | None = Field(default=None, max_length=120)
    contact_phone: str | None = Field(default=None, max_length=40)
    quantity_collected: Decimal | None = Field(default=None, gt=0)
    quantity_delivered: Decimal | None = Field(default=None, gt=0)
    pickup_confirmed: bool = False
    recipient_confirmed: bool = False
    delivery_confirmation: str = Field(default="", max_length=255)
    notes: str = Field(default="", max_length=1000)


class MatchFactorScores(BaseModel):
    expiry: float
    distance: float
    quantity: float
    category: float
    pickup: float


class NGOMatchResponse(BaseModel):
    ngo_id: int
    ngo_name: str
    organization_name: str
    organization_location: str
    distance_km: float | None
    requested_quantity: Decimal
    quantity_unit: str
    factor_scores: MatchFactorScores
    overall_score: float
    explanation: str


class DonationMatchResponse(BaseModel):
    donation_id: int
    title: str
    category: str
    available_quantity: Decimal
    quantity_unit: str
    expires_at: datetime | None
    expiry_level: str
    pickup_address: str
    matches: list[NGOMatchResponse]
