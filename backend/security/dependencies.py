from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.database.session import get_db
from backend.models.user import User
from backend.repositories.user_repository import UserRepository
from backend.security.token import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_prefix}/auth/login")

DatabaseSession = Annotated[
    Session,
    Depends(get_db),
]

AccessToken = Annotated[
    str,
    Depends(oauth2_scheme),
]


def credentials_exception() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciales no validas",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: AccessToken,
    db: DatabaseSession,
) -> User:
    try:
        user_id = decode_access_token(token)

    except InvalidTokenError:
        raise credentials_exception() from None

    repository = UserRepository(db)

    user = repository.get_by_id(user_id)

    if user is None or not user.is_active:
        raise credentials_exception()

    return user


CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]


def require_superuser(
    current_user: CurrentUser,
) -> User:
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permisos insuficientes",
        )

    return current_user


CurrentSuperuser = Annotated[
    User,
    Depends(require_superuser),
]
