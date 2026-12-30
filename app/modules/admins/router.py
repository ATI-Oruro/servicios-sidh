"""Endpoints FastAPI para gestión de usuarios Administradores (Solo ADMIN)."""

from fastapi import APIRouter, Depends, Request, status

from app.core.enums import RolEnum
from app.core.rbac import CurrentUser, get_auth_repository, require_roles
from app.modules.admins.schemas import AdminCreate, AdminEstadoUpdate, AdminResponse
from app.modules.admins.service import AdminsService
from app.modules.auditoria.repository import AuditoriaRepositoryProtocol
from app.modules.auth.repository import AuthRepositoryProtocol
from app.modules.auth.router import get_auditoria_repository

router = APIRouter(prefix="/admins", tags=["Administradores"])


def get_admins_service(
    auth_repo: AuthRepositoryProtocol = Depends(get_auth_repository),
    audit_repo: AuditoriaRepositoryProtocol = Depends(get_auditoria_repository),
) -> AdminsService:
    return AdminsService(auth_repo=auth_repo, audit_repo=audit_repo)


@router.post(
    "",
    response_model=AdminResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un nuevo usuario Administrador (Solo ADMIN)",
)
def crear_admin(
    payload: AdminCreate,
    request: Request,
    current_admin: CurrentUser = Depends(require_roles(RolEnum.ADMIN)),
    service: AdminsService = Depends(get_admins_service),
):
    ip = request.client.host if request.client else None
    return service.crear_admin(payload=payload, current_admin=current_admin, ip_origen=ip)


@router.get(
    "",
    response_model=list[AdminResponse],
    summary="Listar todos los usuarios Administradores (Solo ADMIN)",
)
def listar_admins(
    _current_admin: CurrentUser = Depends(require_roles(RolEnum.ADMIN)),
    service: AdminsService = Depends(get_admins_service),
):
    return service.listar_admins()


@router.patch(
    "/{admin_id}/estado",
    response_model=AdminResponse,
    summary="Activar o suspender otro usuario Administrador (Solo ADMIN)",
)
def cambiar_estado_admin(
    admin_id: int,
    payload: AdminEstadoUpdate,
    request: Request,
    current_admin: CurrentUser = Depends(require_roles(RolEnum.ADMIN)),
    service: AdminsService = Depends(get_admins_service),
):
    ip = request.client.host if request.client else None
    return service.cambiar_estado_admin(
        admin_id=admin_id,
        nuevo_estado=payload.estado,
        current_admin=current_admin,
        ip_origen=ip,
    )
