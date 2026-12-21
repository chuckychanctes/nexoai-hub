from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.core.exceptions import NexoAIException
from backend.models.user import User
from backend.repositories.user_repository import UserRepository
from backend.schemas.auth import TokenResponse
from backend.schemas.user import UserCreate, UserSchema
from backend.security.password import hash_password, verify_password
from backend.security.token import create_access_token

DUMMY_PASSWORD_HASH = hash_password("DummyPasswordNotForAuthentication123!")


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = UserRepository(db)

    def register(
        self,
        data: UserCreate,
    ) -> UserSchema:
        existing_user = self.repository.get_by_email(data.email)

        if existing_user is not None:
            raise NexoAIException(
                message="El correo ya esta registrado",
                status_code=409,
                code="EMAIL_ALREADY_REGISTERED",
            )

        user = User(
            email=data.email,
            full_name=data.full_name,
            password_hash=hash_password(data.password),
            is_active=True,
            is_superuser=False,
        )

        try:
            self.repository.create(user)
            self.db.commit()

        except IntegrityError:
            self.db.rollback()

            raise NexoAIException(
                message="No se pudo registrar el usuario",
                status_code=409,
                code="USER_REGISTRATION_CONFLICT",
            ) from None

        return UserSchema.model_validate(user)

    def authenticate(
        self,
        email: str,
        password: str,
    ) -> TokenResponse:
        user = self.repository.get_by_email(email)

        stored_hash = user.password_hash if user is not None else DUMMY_PASSWORD_HASH

        password_valid = verify_password(
            password,
            stored_hash,
        )

        if user is None or not password_valid or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales incorrectas",
                headers={"WWW-Authenticate": "Bearer"},
            )

        token = create_access_token(user.id)

        return TokenResponse(
            access_token=token,
            expires_in=(settings.jwt_access_token_expire_minutes * 60),
        )
