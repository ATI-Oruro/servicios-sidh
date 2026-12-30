"""Servicio de gestión de usuarios Administradores (RBAC + ISO 27001 anti-lockout)."""

from typing import Any

from app.core.enums import EstadoUsuarioEnum, RolEnum
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.rbac import CurrentUser
from app.core.security import hash_password, mask_pii, validate_password_policy
from app.modules.admins.schemas import AdminCreate
from app.modules.auditoria.repository import AuditoriaRepositoryProtocol
from app.modules.auth.repository import AuthRepositoryProtocol


class AdminsService:
    def __init__(
        self,
        auth_repo: AuthRepositoryProtocol,
        audit_repo: AuditoriaRepositoryProtocol,
    ):
        self._auth_repo = auth_repo
        self._audit_repo = audit_repo

    def crear_admin(
        self,
        *,
        payload: AdminCreate,
        current_admin: CurrentUser,
        ip_origen: str | None = None,
    ) -> Any:
        validate_password_policy(payload.password)
        if self._auth_repo.get_by_correo(payload.correo) is not None:
            raise ConflictError("El correo electrónico ya se encuentra registrado en el sistema.")

        nuevo = self._auth_repo.create_usuario(
            correo=payload.correo,
            password_hash=hash_password(payload.password),
            rol=RolEnum.ADMIN,
            estado=EstadoUsuarioEnum.ACTIVO,
        )
        self._audit_repo.registrar(
            usuario_id=current_admin.id,
            accion="ADMIN_CREADO",
            entidad="Usuario",
            entidad_id=str(nuevo.id),
            ip_origen=ip_origen,
            detalle_sanitizado={"correo": mask_pii(nuevo.correo)},
        )
        return nuevo

    def listar_admins(self) -> list[Any]:
        return self._auth_repo.list_by_rol(RolEnum.ADMIN)

    def cambiar_estado_admin(
        self,
        *,
        admin_id: int,
        nuevo_estado: EstadoUsuarioEnum,
        current_admin: CurrentUser,
        ip_origen: str | None = None,
    ) -> Any:
        if nuevo_estado not in (EstadoUsuarioEnum.ACTIVO, EstadoUsuarioEnum.SUSPENDIDO):
            raise BusinessRuleError("Solo se permite cambiar el estado a ACTIVO o SUSPENDIDO.")
        if admin_id == current_admin.id:
            raise BusinessRuleError(
                "Un administrador no puede suspender o modificar su propia cuenta."
            )

        objetivo = self._auth_repo.get_by_id(admin_id)
        if objetivo is None or objetivo.rol != RolEnum.ADMIN:
            raise NotFoundError("Usuario administrador no encontrado.")

        objetivo.estado = nuevo_estado
        updated = self._auth_repo.save_usuario(objetivo)
        self._audit_repo.registrar(
            usuario_id=current_admin.id,
            accion="ADMIN_ESTADO_ACTUALIZADO",
            entidad="Usuario",
            entidad_id=str(updated.id),
            ip_origen=ip_origen,
            detalle_sanitizado={"estado": nuevo_estado.value},
        )
        return updated
