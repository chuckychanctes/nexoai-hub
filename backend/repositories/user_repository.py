from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.user import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_all(self) -> list[User]:
        statement = select(User).order_by(
            User.created_at.desc(),
            User.id,
        )

        return list(self.db.scalars(statement).all())

    def get_by_id(
        self,
        user_id: UUID,
    ) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(
        self,
        email: str,
    ) -> User | None:
        statement = select(User).where(User.email == email.strip().lower())

        return self.db.scalar(statement)

    def create(self, user: User) -> User:
        user.email = user.email.strip().lower()

        self.db.add(user)
        self.db.flush()
        self.db.refresh(user)

        return user

    def update(
        self,
        user: User,
        changes: dict,
    ) -> User:
        allowed_fields = {
            "full_name",
            "password_hash",
            "is_active",
        }

        for field, value in changes.items():
            if field not in allowed_fields:
                raise ValueError(f"Campo no permitido: {field}")

            setattr(user, field, value)

        self.db.flush()
        self.db.refresh(user)

        return user

    def delete(self, user: User) -> None:
        self.db.delete(user)
        self.db.flush()
