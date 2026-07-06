"""Run once to create a placeholder dev user (owner for uploads until real auth exists)."""

from sqlalchemy.orm import Session

from .db import SessionLocal
from .models import User

DEV_USER_EMAIL = "dev@local"


def seed_dev_user(db: Session) -> int:
    user = db.query(User).filter_by(email=DEV_USER_EMAIL).first()
    if user is None:
        user = User(email=DEV_USER_EMAIL, hashed_password="unused")
        db.add(user)
        db.commit()
        db.refresh(user)
    return user.id


if __name__ == "__main__":
    db = SessionLocal()
    try:
        print(f"dev user id: {seed_dev_user(db)}")
    finally:
        db.close()
