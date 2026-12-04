import os

from sqlalchemy import select

from app.auth import hash_password
from app.database import Base, SessionLocal, engine
from app.models import User, UserRole


def main():
    email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("ADMIN_PASSWORD", "")
    full_name = os.getenv("ADMIN_NAME", "FoodLoop Administrator").strip()
    if not email or len(password) < 12:
        raise SystemExit("Set ADMIN_EMAIL and ADMIN_PASSWORD (at least 12 characters) before running this command.")

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == email)):
            raise SystemExit("An account with ADMIN_EMAIL already exists.")
        db.add(User(email=email, password_hash=hash_password(password), full_name=full_name, role=UserRole.admin))
        db.commit()
    print(f"Administrator account created for {email}.")


if __name__ == "__main__":
    main()
