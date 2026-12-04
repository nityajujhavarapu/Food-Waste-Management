from app.models import User, UserRole
from app.schemas import UserResponse


def serialize_user(user: User) -> UserResponse:
    profile = user.donor_profile or user.ngo_profile
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        role=user.role.value if isinstance(user.role, UserRole) else user.role,
        organization_name=profile.organization_name if profile else None,
        organization_type=profile.organization_type if profile else None,
        address=profile.address if profile else None,
        service_area=getattr(profile, "service_area", None) if profile else None,
        latitude=getattr(profile, "latitude", None) if profile else None,
        longitude=getattr(profile, "longitude", None) if profile else None,
        required_categories=getattr(profile, "required_categories", None) if profile else None,
        dietary_requirements=getattr(profile, "dietary_requirements", None) if profile else None,
        quantity_requirement=getattr(profile, "quantity_requirement", None) if profile else None,
        pickup_window_hours=getattr(profile, "pickup_window_hours", None) if profile else None,
    )
