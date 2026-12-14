from fastapi import APIRouter

from backend.schemas.common import APIResponse
from backend.services.module_service import (
    get_module,
    get_module_summary,
    get_modules,
)

router = APIRouter(
    prefix="/modules",
    tags=["Modulos"],
)


@router.get("", response_model=APIResponse)
def listar_modulos():
    return APIResponse(
        message="Modulos disponibles",
        data=get_modules(),
    )


@router.get("/summary", response_model=APIResponse)
def resumen_modulos():
    return APIResponse(
        message="Resumen de modulos",
        data=get_module_summary(),
    )


@router.get("/{module_id}", response_model=APIResponse)
def obtener_modulo(module_id: str):
    return APIResponse(
        message="Modulo encontrado",
        data=get_module(module_id),
    )
