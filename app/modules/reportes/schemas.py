"""Esquemas Pydantic v2 para reportes estadísticos (Barras, Torta y Líneas)."""

from datetime import date

from pydantic import BaseModel, Field


class KpisResumenAdmin(BaseModel):
    total_establecimientos_aprobados: int
    total_solicitudes_pendientes: int
    total_habitaciones: int
    habitaciones_ocupadas: int
    habitaciones_libres: int
    tasa_ocupacion_porcentaje: float
    total_ingresos: int
    total_salidas: int
    total_permanencias: int
    total_nacionales: int
    total_extranjeros: int
    porcentaje_extranjeros: float
    partes_enviadas: int
    partes_sin_movimiento: int


class SerieMovimientoDiario(BaseModel):
    """Punto para gráfico de barras/líneas de movimientos por fecha."""

    fecha: date
    ingresos: int
    salidas: int
    permanencias: int
    nacionales: int
    extranjeros: int


class PorcionTorta(BaseModel):
    """Elemento para gráfico de torta o dona."""

    etiqueta: str
    valor: int
    porcentaje: float


class BarraNacionalidad(BaseModel):
    """Elemento para gráfico de barras de afluencia por nacionalidad."""

    codigo: str
    nacionalidad: str
    ingresos: int
    permanencias: int
    total: int


class BarraTipoEstablecimiento(BaseModel):
    """Elemento para gráfico de barras por tipo de establecimiento."""

    tipo_establecimiento: str
    establecimientos: int
    ingresos: int
    permanencias: int
    total_movimientos: int


class LineaAfluenciaDiaria(BaseModel):
    """Punto diario para gráfico de líneas comparando Nacionales vs. Extranjeros."""

    fecha: date
    nacionales: int
    extranjeros: int
    total: int


class LineaTendenciaMensual(BaseModel):
    """Punto mensual (YYYY-MM) para gráfico de líneas de tendencia y estacionalidad."""

    periodo: str
    ingresos: int
    salidas: int
    permanencias: int
    nacionales: int
    extranjeros: int


class ReporteMovimientosResponse(BaseModel):
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    id_establecimiento: int | None = None
    total_ingresos: int
    total_salidas: int
    total_permanencias: int
    serie_diaria: list[SerieMovimientoDiario] = Field(default_factory=list)


class ReporteAfluenciaOrigenResponse(BaseModel):
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    torta_origen: list[PorcionTorta] = Field(default_factory=list)
    torta_departamentos_bolivia: list[PorcionTorta] = Field(default_factory=list)
    torta_estados_civiles: list[PorcionTorta] = Field(default_factory=list)
    barras_nacionalidades: list[BarraNacionalidad] = Field(default_factory=list)


class ReporteLineasResponse(BaseModel):
    """Datasets para gráficos de líneas (afluencia diaria por origen y tendencia mensual)."""

    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    afluencia_diaria: list[LineaAfluenciaDiaria] = Field(default_factory=list)
    tendencia_mensual: list[LineaTendenciaMensual] = Field(default_factory=list)


class DashboardAdminResponse(BaseModel):
    """Respuesta consolidada para el dashboard analítico del Administrador."""

    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    kpis: KpisResumenAdmin
    barras_movimientos_por_fecha: list[SerieMovimientoDiario] = Field(default_factory=list)
    torta_origen_huespedes: list[PorcionTorta] = Field(default_factory=list)
    torta_departamentos_bolivia: list[PorcionTorta] = Field(default_factory=list)
    barras_top_nacionalidades: list[BarraNacionalidad] = Field(default_factory=list)
    barras_por_tipo_establecimiento: list[BarraTipoEstablecimiento] = Field(default_factory=list)
    lineas_afluencia_diaria: list[LineaAfluenciaDiaria] = Field(default_factory=list)
    lineas_tendencia_mensual: list[LineaTendenciaMensual] = Field(default_factory=list)
