from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.auth import hash_password
from app.database import Base, SessionLocal, engine
from app.models import (
    DonationHistory,
    DonationRequest,
    DonationStatus,
    DonorProfile,
    FoodDonation,
    NGOProfile,
    Notification,
    PickupDelivery,
    RequestStatus,
    User,
)


DEMO_PASSWORD = "Demo@123"
DEMO_ADMIN_EMAIL = "admin@foodloop.demo"
DEMO_EMAILS = {
    "greenleaf@foodloop.demo",
    "freshmart@foodloop.demo",
    "campus@foodloop.demo",
    "helpinghands@foodloop.demo",
    "hopefoundation@foodloop.demo",
    "careshare@foodloop.demo",
    DEMO_ADMIN_EMAIL,
}

USERS = [
    ("greenleaf@foodloop.demo", "Green Leaf Restaurant", "donor", "Restaurant", "12 T. Nagar Road, Chennai", 13.0418, 80.2341, ""),
    ("freshmart@foodloop.demo", "Fresh Mart Supermarket", "donor", "Supermarket", "45 Anna Nagar, Chennai", 13.0850, 80.2101, ""),
    ("campus@foodloop.demo", "Campus Food Services", "donor", "Institutional kitchen", "Guindy Campus Road, Chennai", 13.0108, 80.2206, ""),
    ("helpinghands@foodloop.demo", "Helping Hands NGO", "recipient", "Community NGO", "T. Nagar, Chennai", 13.0418, 80.2341, "Prepared Meals,Vegetables"),
    ("hopefoundation@foodloop.demo", "Hope Foundation", "recipient", "Food charity", "Anna Nagar, Chennai", 13.0850, 80.2101, "Fruits,Bakery Products,Groceries"),
    ("careshare@foodloop.demo", "Care & Share Trust", "recipient", "Community Trust", "Guindy, Chennai", 13.0108, 80.2206, "Prepared Meals,Fruits,Vegetables,Bakery Products,Dairy Products,Packaged Food,Groceries"),
]


def utc_now():
    return datetime.now(timezone.utc)


def get_or_create_user(db, email, name, role, organization_type, address, latitude, longitude, required_categories=""):
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            email=email,
            password_hash=hash_password(DEMO_PASSWORD),
            full_name=name,
            phone="+91 90000 00000",
            role=role,
            is_active=True,
        )
        db.add(user)
        db.flush()
    else:
        user.full_name = name
        user.phone = "+91 90000 00000"
        user.role = role
        user.is_active = True
        user.password_hash = hash_password(DEMO_PASSWORD)

    if role == "donor":
        profile = user.donor_profile or DonorProfile(user_id=user.id)
        if profile not in db:
            db.add(profile)
        profile.organization_name = name
        profile.organization_type = organization_type
        profile.address = address
        profile.latitude = latitude
        profile.longitude = longitude
        profile.user = user
    else:
        profile = user.ngo_profile or NGOProfile(user_id=user.id)
        if profile not in db:
            db.add(profile)
        profile.organization_name = name
        profile.organization_type = organization_type
        profile.address = address
        profile.service_area = "Chennai"
        profile.latitude = latitude
        profile.longitude = longitude
        profile.required_categories = required_categories
        profile.dietary_requirements = "vegetarian" if email in {"helpinghands@foodloop.demo", "hopefoundation@foodloop.demo"} else "any"
        profile.quantity_requirement = Decimal("20")
        profile.pickup_window_hours = 24
        profile.user = user
    return user


def add_notification(db, user_id, title, message, category, dedup_key, is_read=False, created_at=None):
    notification = db.scalar(select(Notification).where(Notification.user_id == user_id, Notification.dedup_key == dedup_key))
    if notification is None:
        notification = Notification(
            user_id=user_id,
            title=title,
            message=message,
            category=category,
            dedup_key=dedup_key,
            is_read=is_read,
            created_at=created_at or utc_now(),
        )
        db.add(notification)
    else:
        notification.title = title
        notification.message = message
        notification.category = category


def seed_demo(db=None):
    owns_db = db is None
    db = db or SessionLocal()
    Base.metadata.create_all(bind=engine)
    try:
        users = {}
        for email, name, role, org_type, address, lat, lon, categories in USERS:
            users[email] = get_or_create_user(db, email, name, role, org_type, address, lat, lon, categories)

        admin = db.scalar(select(User).where(User.email == DEMO_ADMIN_EMAIL))
        if admin is None:
            admin = User(
                email=DEMO_ADMIN_EMAIL,
                password_hash=hash_password(DEMO_PASSWORD),
                full_name="FoodLoop Administration",
                phone="+91 90000 00001",
                role="admin",
                is_active=True,
            )
            db.add(admin)
            db.flush()
        else:
            admin.full_name = "FoodLoop Administration"
            admin.phone = "+91 90000 00001"
            admin.role = "admin"
            admin.is_active = True
            admin.password_hash = hash_password(DEMO_PASSWORD)
        db.flush()

        now = utc_now()
        specs = [
            ("[DEMO] Vegetarian Meal Boxes", "greenleaf@foodloop.demo", "Prepared Meals", "50", "Meals", 18, "Fresh vegetarian meal boxes", "vegetarian", "Maintain at 2-6 C"),
            ("[DEMO] Fresh Apples", "freshmart@foodloop.demo", "Fruits", "25", "kg", 36, "Grade-A surplus apples", "vegetarian", "Keep refrigerated"),
            ("[DEMO] Vegetable Rice", "greenleaf@foodloop.demo", "Prepared Meals", "35", "Meals", 14, "Vegetable rice portions", "vegetarian", "Keep hot until collection"),
            ("[DEMO] Bread Packets", "freshmart@foodloop.demo", "Bakery Products", "40", "Packets", 22, "Fresh unsold bread packets", "vegetarian", "Store in cool, dry area"),
            ("[DEMO] Vegetable Biryani", "campus@foodloop.demo", "Prepared Meals", "60", "Meals", 28, "Vegetarian vegetable biryani", "vegetarian", "Collect within safe window"),
            ("[DEMO] Milk Packets", "freshmart@foodloop.demo", "Dairy Products", "30", "Litres", 12, "Sealed chilled milk packets", "vegetarian", "Keep below 4 C"),
            ("[DEMO] Fresh Vegetables", "freshmart@foodloop.demo", "Vegetables", "45", "kg", 24, "Mixed fresh vegetables", "vegetarian", "Refrigerate after pickup"),
            ("[DEMO] Bakery Assortment", "greenleaf@foodloop.demo", "Bakery Products", "20", "kg", 20, "Daily bakery assortment", "vegetarian", "Keep in original packaging"),
            ("[DEMO] Packaged Lunch Boxes", "campus@foodloop.demo", "Packaged Food", "40", "Meals", 16, "Sealed vegetarian lunch boxes", "vegetarian", "Keep refrigerated"),
            ("[DEMO] Rice and Curry", "greenleaf@foodloop.demo", "Prepared Meals", "30", "Meals", 10, "Rice and vegetable curry", "vegetarian", "Keep hot or chilled"),
            ("[DEMO] Grocery Packages", "freshmart@foodloop.demo", "Groceries", "25", "Packets", -36, "Dry grocery packages", "vegetarian", "No longer safe for collection"),
            ("[DEMO] Cancelled Fruit Boxes", "campus@foodloop.demo", "Fruits", "20", "Boxes", 48, "Cancelled surplus fruit boxes", "vegetarian", "Cancelled demonstration listing"),
        ]

        statuses = [
            DonationStatus.available.value,
            DonationStatus.available.value,
            DonationStatus.available.value,
            DonationStatus.requested.value,
            DonationStatus.requested.value,
            DonationStatus.accepted.value,
            DonationStatus.pickup_scheduled.value,
            DonationStatus.picked_up.value,
            DonationStatus.delivered.value,
            DonationStatus.delivered.value,
            DonationStatus.expired.value,
            DonationStatus.cancelled.value,
        ]
        available_by_status = {
            0: "50", 1: "25", 2: "35", 3: "30", 4: "30", 5: "18", 6: "30", 7: "20",
            8: "0", 9: "0", 10: "0", 11: "0",
        }
        donations = {}
        for index, (title, email, category, quantity, unit, hours, description, dietary, storage) in enumerate(specs):
            donor = users[email]
            donation = db.scalar(select(FoodDonation).where(FoodDonation.donor_id == donor.id, FoodDonation.title == title))
            expires_at = now - timedelta(hours=36) if hours < 0 else now + timedelta(hours=hours)
            prepared_at = now - timedelta(hours=4)
            if donation is None:
                donation = FoodDonation(donor_id=donor.id, title=title)
                db.add(donation)
            donation.description = description
            donation.quantity_total = float(Decimal(quantity))
            donation.available_quantity = Decimal(available_by_status[index])
            donation.quantity_unit = unit
            donation.category = category
            donation.prepared_at = prepared_at
            donation.expires_at = expires_at
            donation.pickup_address = donor.donor_profile.address
            donation.storage_requirements = storage
            donation.additional_instructions = "Demo listing - collect from the main reception desk."
            donation.dietary_type = dietary
            donation.status = statuses[index]
            donations[title] = donation

        db.flush()

        request_specs = [
            ("[DEMO] Bread Packets", "helpinghands@foodloop.demo", "10", 10, "Pickup before lunch", RequestStatus.pending.value, "Helping Hands would like these bread packets for community breakfast."),
            ("[DEMO] Vegetable Biryani", "helpinghands@foodloop.demo", "30", 30, "Afternoon pickup", RequestStatus.pending.value, "Prepared meal boxes for an evening relief camp."),
            ("[DEMO] Milk Packets", "careshare@foodloop.demo", "12", 0, "Morning pickup", RequestStatus.accepted.value, "Milk cartons for sheltered families."),
            ("[DEMO] Fresh Vegetables", "hopefoundation@foodloop.demo", "15", 0, "Scheduled pickup at 3 PM", RequestStatus.pickup_scheduled.value, "Fresh vegetables for the community kitchen."),
            ("[DEMO] Bakery Assortment", "hopefoundation@foodloop.demo", "20", 20, "Immediate collection", RequestStatus.picked_up.value, "Bakery items for evening distribution."),
            ("[DEMO] Packaged Lunch Boxes", "careshare@foodloop.demo", "40", 40, "Morning collection", RequestStatus.delivered.value, "Sealed lunch boxes for field volunteers."),
            ("[DEMO] Rice and Curry", "helpinghands@foodloop.demo", "30", 30, "Evening pickup", RequestStatus.delivered.value, "Hot meal delivery for 30 beneficiaries."),
            ("[DEMO] Fresh Apples", "hopefoundation@foodloop.demo", "15", 0, "Flexible pickup", RequestStatus.rejected.value, "Apples for a nutrition programme."),
        ]
        for idx, (title, recipient_email, quantity, meals, pickup_pref, request_status, message) in enumerate(request_specs):
            donation = donations[title]
            recipient = users[recipient_email]
            request = db.scalar(
                select(DonationRequest).where(
                    DonationRequest.donation_id == donation.id,
                    DonationRequest.recipient_id == recipient.id,
                )
            )
            if request is None:
                request = DonationRequest(donation_id=donation.id, recipient_id=recipient.id)
                db.add(request)
                db.flush()
            request.requested_quantity = Decimal(quantity)
            request.meals_required = meals
            request.pickup_preference = pickup_pref
            request.preferred_pickup_at = now + timedelta(hours=[6, 5, 4, 3, 2, 1, 1, 8][idx])
            request.status = request_status
            request.message = message

            if request_status in {
                RequestStatus.accepted.value,
                RequestStatus.pickup_scheduled.value,
                RequestStatus.picked_up.value,
                RequestStatus.delivered.value,
            }:
                pickup = request.pickup or PickupDelivery(request_id=request.id)
                if pickup not in db:
                    db.add(pickup)
                pickup.pickup_address = donation.pickup_address
                pickup.contact_name = recipient.full_name
                pickup.contact_phone = "+91 90000 00100"
                pickup.delivery_partner = "FoodLoop Demo Logistics"
                if request_status == RequestStatus.accepted.value:
                    pickup.scheduled_at = now + timedelta(hours=4)
                    pickup.notes = "Accepted request awaiting pickup confirmation."
                elif request_status == RequestStatus.pickup_scheduled.value:
                    pickup.scheduled_at = now + timedelta(hours=3)
                    pickup.notes = "Pickup confirmed by the donor."
                elif request_status == RequestStatus.picked_up.value:
                    pickup.scheduled_at = now - timedelta(hours=2)
                    pickup.collected_at = now - timedelta(hours=1)
                    pickup.quantity_collected = request.requested_quantity
                    pickup.pickup_confirmed = True
                    pickup.notes = "Collected by NGO representatives."
                elif request_status == RequestStatus.delivered.value:
                    pickup.scheduled_at = now - timedelta(hours=5)
                    pickup.collected_at = now - timedelta(hours=4)
                    pickup.delivery_initiated_at = now - timedelta(hours=2)
                    pickup.completed_at = now - timedelta(minutes=30)
                    pickup.quantity_collected = request.requested_quantity
                    pickup.quantity_delivered = request.requested_quantity
                    pickup.pickup_confirmed = True
                    pickup.recipient_confirmed = True
                    pickup.delivery_confirmation = "Confirmed at recipient collection point"
                    pickup.notes = "Successful demonstration delivery."

        db.flush()

        now_minus = lambda minutes: now - timedelta(minutes=minutes)
        for email in ("greenleaf@foodloop.demo", "freshmart@foodloop.demo", "campus@foodloop.demo"):
            user = users[email]
            add_notification(db, user.id, "New NGO request", "A recipient organization submitted a demonstration request.", "request", f"demo:request:{email}", False, now_minus(25))
            add_notification(db, user.id, "Pickup activity", "A scheduled pickup or delivery needs tracking.", "pickup", f"demo:pickup:{email}", False, now_minus(90))
        for email in ("helpinghands@foodloop.demo", "hopefoundation@foodloop.demo", "careshare@foodloop.demo"):
            user = users[email]
            add_notification(db, user.id, "Food available nearby", "New demonstration donations are available in Chennai.", "donation", f"demo:available:{email}", False, now_minus(40))
            add_notification(db, user.id, "Request update", "Your demonstration request status is available in My Requests.", "request", f"demo:request-status:{email}", True, now_minus(180))
        add_notification(db, admin.id, "Demo redistribution completed", "Two demonstration donations have been delivered successfully.", "tracking", "demo:admin-delivered", False, now_minus(30))
        add_notification(db, admin.id, "Demo expiry watch", "One demonstration donation is already expired and excluded from matching.", "expiry", "demo:admin-expiry", False, now_minus(60))

        db.commit()
        return {
            "users": 7,
            "donations": len(donations),
            "requests": len(request_specs),
        }
    finally:
        if owns_db:
            db.close()


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    result = seed_demo()
    print("FoodLoop demonstration data seeded.")
    print(f"Seeded users: {result['users']} | donations: {result['donations']} | requests: {result['requests']}")
    print("Common demo password: Demo@123")
    print("greenleaf@foodloop.demo")
    print("freshmart@foodloop.demo")
    print("campus@foodloop.demo")
    print("helpinghands@foodloop.demo")
    print("hopefoundation@foodloop.demo")
    print("careshare@foodloop.demo")
    print("admin@foodloop.demo")


def reset_demo(db=None):
    owns_db = db is None
    db = db or SessionLocal()
    try:
        demo_users = db.scalars(
            select(User).where(User.email.in_(DEMO_EMAILS - {DEMO_ADMIN_EMAIL}))
        ).all()
        donor_ids = [user.id for user in demo_users]
        if not donor_ids:
            db.commit()
            return {"deleted": 0}

        demo_donation_ids = [
            row[0] for row in db.execute(
                select(FoodDonation.id).where(
                    FoodDonation.donor_id.in_(donor_ids),
                    FoodDonation.title.like("[DEMO]%"),
                )
            ).all()
        ]
        demo_request_ids = []
        if demo_donation_ids:
            demo_request_ids = [
                row[0] for row in db.execute(
                    select(DonationRequest.id).where(DonationRequest.donation_id.in_(demo_donation_ids))
                ).all()
            ]
        if demo_request_ids:
            db.query(PickupDelivery).filter(PickupDelivery.request_id.in_(demo_request_ids)).delete(synchronize_session=False)
            db.query(DonationRequest).filter(DonationRequest.id.in_(demo_request_ids)).delete(synchronize_session=False)
        if demo_donation_ids:
            db.query(DonationHistory).filter(DonationHistory.donation_id.in_(demo_donation_ids)).delete(synchronize_session=False)
            db.query(FoodDonation).filter(FoodDonation.id.in_(demo_donation_ids)).delete(synchronize_session=False)

        demo_user_ids = [user.id for user in demo_users]
        db.query(Notification).filter(Notification.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
        db.query(DonorProfile).filter(DonorProfile.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
        db.query(NGOProfile).filter(NGOProfile.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
        admin = db.scalar(select(User).where(User.email == DEMO_ADMIN_EMAIL))
        if admin:
            db.query(Notification).filter(
                Notification.user_id == admin.id,
                Notification.dedup_key.like("demo:%"),
            ).delete(synchronize_session=False)
        for user in demo_users:
            db.delete(user)
        db.commit()
        return {"deleted_users": len(demo_users), "deleted_donations": len(demo_donation_ids), "deleted_requests": len(demo_request_ids)}
    finally:
        if owns_db:
            db.close()
