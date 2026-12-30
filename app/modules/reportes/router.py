"""Endpoints FastAPI de reportes estadísticos para Administradores (Solo ADMIN)."""

from datetime import date

from fastapi import APIRouter, Depends

from app.core.enums import RolEnum
from app.core.rbac import CurrentUser, require_roles
from app.modules.catalogos.repository import CatalogosRepositoryProtocol
from app.modules.catalogos.router import get_catalogos_repository
from app.modules.establecimientos.repository import EstablecimientosRepositoryProtocol
from app.modules.establecimientos.router import get_establecimientos_repository
from app.modules.habitaciones.repository import HabitacionesRepositoryProtocol
from app.modules.habitaciones.router import get_habitaciones_repository
from app.modules.partes_diarias.repository import PartesDiariasRepositoryProtocol
from app.modules.partes_diarias.router import get_partes_diarias_repository
from app.modules.reportes.schemas import (
    DashboardAdminResponse,
    ReporteAfluenciaOrigenResponse,
    ReporteLineasResponse,
    ReporteMovimientosResponse,
)
from app.modules.reportes.service import ReportesAdminService

router = APIRouter(prefix="/reportes", tags=["Reportes Estadísticos (Admin)"])


def get_reportes_service(
    partes_repo: PartesDiariasRepositoryProtocol = Depends(get_partes_diarias_repository),
    est_repo: EstablecimientosRepositoryProtocol = Depends(get_establecimientos_repository),
    hab_repo: HabitacionesRepositoryProtocol = Depends(get_habitaciones_repository),
    cat_repo: CatalogosRepositoryProtocol = Depends(get_catalogos_repository),
) -> ReportesAdminService:
    return ReportesAdminService(
        partes_repo=partes_repo,
        est_repo=est_repo,
        hab_repo=hab_repo,
        cat_repo=cat_repo,
    )


@router.get(
    "/dashboard",
    response_model=DashboardAdminResponse,
    summary="Dashboard consolidado (KPIs, barras, tortas y líneas) para Administradores",
)
def get_dashboard(
    fecha_inicio: date | None = None,
    fecha_fin: date | None = None,
    id_establecimiento: int | None = None,
    id_tipoestablecimiento: int | None = None,
    id_categoria: int | None = None,
    _admin: CurrentUser = Depends(require_roles(RolEnum.ADMIN)),
    service: ReportesAdminService = Depends(get_reportes_service),
):
    return service.dashboard(
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        id_establecimiento=id_establecimiento,
        id_tipoestablecimiento=id_tipoestablecimiento,
        id_categoria=id_categoria,
    )


@router.get(
    "/movimientos",
    response_model=ReporteMovimientosResponse,
    summary="Serie diaria de ingresos, salidas y permanencias (Gráfico de Barras/Líneas)",
)
def get_movimientos(
    fecha_inicio: date | None = None,
    fecha_fin: date | None = None,
    id_establecimiento: int | None = None,
    _admin: CurrentUser = Depends(require_roles(RolEnum.ADMIN)),
    service: ReportesAdminService = Depends(get_reportes_service),
):
    return service.movimientos(
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        id_establecimiento=id_establecimiento,
    )


@router.get(
    "/afluencia-origen",
    response_model=ReporteAfluenciaOrigenResponse,
    summary="Afluencia Nacionales vs. Extranjeros, departamentos y nacionalidades (Torta/Barras)",
)
def get_afluencia_origen(
    fecha_inicio: date | None = None,
    fecha_fin: date | None = None,
    id_establecimiento: int | None = None,
    _admin: CurrentUser = Depends(require_roles(RolEnum.ADMIN)),
    service: ReportesAdminService = Depends(get_reportes_service),
):
    return service.afluencia_origen(
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        id_establecimiento=id_establecimiento,
    )


@router.get(
    "/lineas",
    response_model=ReporteLineasResponse,
    summary="Datasets para gráficos de líneas (afluencia diaria por origen y tendencia mensual)",
)
def get_lineas(
    fecha_inicio: date | None = None,
    fecha_fin: date | None = None,
    id_establecimiento: int | None = None,
    _admin: CurrentUser = Depends(require_roles(RolEnum.ADMIN)),
    service: ReportesAdminService = Depends(get_reportes_service),
):
    return service.lineas(
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        id_establecimiento=id_establecimiento,
    )
