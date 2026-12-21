from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import OAuth2PasswordRequestForm

from backend.schemas.auth import TokenResponse
from backend.schemas.common import APIResponse
from backend.schemas.user import UserCreate, UserSchema
from backend.security.dependencies import (
    CurrentUser,
    DatabaseSession,
)
from backend.services.auth_service import AuthService

router = APIRouter(
    prefix="/auth",
    tags=["Autenticacion"],
)


@router.post(
    "/register",
    response_model=APIResponse,
    status_code=201,
)
def register(
    data: UserCreate,
    db: DatabaseSession,
):
    service = AuthService(db)

    user = service.register(data)

    return APIResponse(
        message="Usuario registrado correctamente",
        data=user,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    form_data: Annotated[
        OAuth2PasswordRequestForm,
        Depends(),
    ],
    db: DatabaseSession,
    response: Response,
):
    if len(form_data.username) > 254 or len(form_data.password) > 128:
        raise HTTPException(
            status_code=401,
            detail="Credenciales incorrectas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    service = AuthService(db)

    token = service.authenticate(
        email=form_data.username,
        password=form_data.password,
    )

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"

    return token


@router.get(
    "/me",
    response_model=APIResponse,
)
def get_me(
    current_user: CurrentUser,
    response: Response,
):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"

    return APIResponse(
        message="Usuario autenticado",
        data=UserSchema.model_validate(current_user),
    )