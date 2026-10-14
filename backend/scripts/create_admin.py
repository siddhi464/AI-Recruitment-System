from getpass import getpass

from sqlalchemy import select

from app.database import SessionLocal
from app.models.user import User
from app.services.auth_service import hash_password


def main():
    email = input("Administrator email: ").strip().lower()
    password = getpass("Administrator password (12+ characters): ")

    if len(password) < 12:
        print("Password must be at least 12 characters.")
        return

    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.email == email))

        if existing:
            print("This email already has an account. No changes made.")
            return

        admin = User(
            email=email,
            password_hash=hash_password(password),
            role="admin",
            is_active=True,
        )

        db.add(admin)
        db.commit()

    print("Administrator account created successfully.")


if __name__ == "__main__":
    main()