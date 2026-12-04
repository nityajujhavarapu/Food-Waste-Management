from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import create_access_token, get_current_user, hash_password, verify_password
from app.database import get_db
from app.models import DonorProfile, NGOProfile, User, UserRole
from app.schemas import LoginRequest, ProfileUpdate, RegisterRequest, TokenResponse, UserResponse
from app.services.users import serialize_user

router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == payload.email.lower())):
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip(),
        role=UserRole(payload.role.value),
    )
    db.add(user)
    db.flush()
    if user.role == UserRole.donor:
        profile = DonorProfile(
            user_id=user.id,
            organization_name=payload.organization_name.strip(),
            organization_type=payload.organization_type.strip(),
            address=payload.address.strip(),
            latitude=payload.latitude,
            longitude=payload.longitude,
        )
    else:
        profile = NGOProfile(
            user_id=user.id,
            organization_name=payload.organization_name.strip(),
            organization_type=payload.organization_type.strip(),
            address=payload.address.strip(),
            service_area=payload.service_area.strip(),
            latitude=payload.latitude,
            longitude=payload.longitude,
            required_categories=payload.required_categories.strip(),
            dietary_requirements=payload.dietary_requirements.strip().lower(),
            quantity_requirement=payload.quantity_requirement,
            pickup_window_hours=payload.pickup_window_hours,
        )
    db.add(profile)
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=create_access_token(user), user=serialize_user(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not verify_password(payload.password, user.password_hash) or not user.is_active:
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    return TokenResponse(access_token=create_access_token(user), user=serialize_user(user))


@router.get("/me", response_model=UserResponse)
def get_profile(user: User = Depends(get_current_user)):
    return serialize_user(user)


@router.patch("/me", response_model=UserResponse)
def update_profile(payload: ProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.full_name = payload.full_name.strip()
    user.phone = payload.phone.strip()
    if payload.address is not None:
        if user.donor_profile:
            user.donor_profile.address = payload.address.strip()
        if user.ngo_profile:
            user.ngo_profile.address = payload.address.strip()
    if payload.latitude is not None:
        if user.donor_profile:
            user.donor_profile.latitude = payload.latitude
        if user.ngo_profile:
            user.ngo_profile.latitude = payload.latitude
    if payload.longitude is not None:
        if user.donor_profile:
            user.donor_profile.longitude = payload.longitude
        if user.ngo_profile:
            user.ngo_profile.longitude = payload.longitude
    if user.ngo_profile:
        if payload.required_categories is not None:
            user.ngo_profile.required_categories = payload.required_categories.strip()
        if payload.dietary_requirements is not None:
            user.ngo_profile.dietary_requirements = payload.dietary_requirements.strip().lower()
        if payload.quantity_requirement is not None:
            user.ngo_profile.quantity_requirement = payload.quantity_requirement
        if payload.pickup_window_hours is not None:
            user.ngo_profile.pickup_window_hours = payload.pickup_window_hours
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(user: User = Depends(get_current_user)):
    # JWTs are stateless; the client discards its bearer token.
    return None
