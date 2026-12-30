"""Servicio de reportes estadísticos para Administradores (Barras, Torta, Líneas y KPIs)."""

from collections import defaultdict
from datetime import date
from typing import Any

from app.core.enums import (
    EstadoEstablecimientoEnum,
    EstadoHabitacionEnum,
    EstadoParteDiariaEnum,
    TipoMovimientoEnum,
)
from app.modules.catalogos.repository import CatalogosRepositoryProtocol
from app.modules.establecimientos.repository import EstablecimientosRepositoryProtocol
from app.modules.habitaciones.repository import HabitacionesRepositoryProtocol
from app.modules.partes_diarias.repository import PartesDiariasRepositoryProtocol
from app.modules.reportes.schemas import (
    BarraNacionalidad,
    BarraTipoEstablecimiento,
    DashboardAdminResponse,
    KpisResumenAdmin,
    LineaAfluenciaDiaria,
    LineaTendenciaMensual,
    PorcionTorta,
    ReporteAfluenciaOrigenResponse,
    ReporteLineasResponse,
    ReporteMovimientosResponse,
    SerieMovimientoDiario,
)


def _porcentaje(parte: int, total: int) -> float:
    return round((parte / total) * 100.0, 2) if total > 0 else 0.0


def _build_torta(conteo: dict[str, int]) -> list[PorcionTorta]:
    total = sum(conteo.values())
    if total == 0:
        return []
    ordenado = sorted(conteo.items(), key=lambda kv: (-kv[1], kv[0]))
    return [
        PorcionTorta(etiqueta=k, valor=v, porcentaje=_porcentaje(v, total)) for k, v in ordenado
    ]


class ReportesAdminService:
    def __init__(
        self,
        partes_repo: PartesDiariasRepositoryProtocol,
        est_repo: EstablecimientosRepositoryProtocol,
        hab_repo: HabitacionesRepositoryProtocol,
        cat_repo: CatalogosRepositoryProtocol,
    ):
        self._partes_repo = partes_repo
        self._est_repo = est_repo
        self._hab_repo = hab_repo
        self._cat_repo = cat_repo

    def _filtrar_contexto(
        self,
        *,
        fecha_inicio: date | None = None,
        fecha_fin: date | None = None,
        id_establecimiento: int | None = None,
        id_tipoestablecimiento: int | None = None,
        id_categoria: int | None = None,
    ) -> tuple[list[Any], list[Any], dict[int, Any], dict[int, Any]]:
        todos_est = self._est_repo.list_establecimientos()
        est_filtrados = [
            e
            for e in todos_est
            if (id_establecimiento is None or e.id == id_establecimiento)
            and (
                id_tipoestablecimiento is None or e.id_tipoestablecimiento == id_tipoestablecimiento
            )
            and (id_categoria is None or e.id_categoria == id_categoria)
        ]
        est_ids = [e.id for e in est_filtrados]

        partes = self._partes_repo.list_partes(
            establecimiento_ids=est_ids,
            estado=EstadoParteDiariaEnum.ENVIADA,
        )
        partes_filtradas = [
            p
            for p in partes
            if (fecha_inicio is None or p.fecha >= fecha_inicio)
            and (fecha_fin is None or p.fecha <= fecha_fin)
        ]

        nacs_map = {n.id: n for n in self._cat_repo.list_nacionalidades()}
        tipos_map = {t.id: t for t in self._cat_repo.list_tipos_establecimiento()}
        return est_filtrados, partes_filtradas, nacs_map, tipos_map

    @staticmethod
    def _es_bolivia(nac: Any | None) -> bool:
        if nac is None:
            return False
        return (
            nac.codificacion.strip().upper() == "BOL"
            or nac.nacionalidad.strip().lower() == "bolivia"
        )

    def dashboard(
        self,
        *,
        fecha_inicio: date | None = None,
        fecha_fin: date | None = None,
        id_establecimiento: int | None = None,
        id_tipoestablecimiento: int | None = None,
        id_categoria: int | None = None,
    ) -> DashboardAdminResponse:
        est_list, partes, nacs_map, tipos_map = self._filtrar_contexto(
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            id_establecimiento=id_establecimiento,
            id_tipoestablecimiento=id_tipoestablecimiento,
            id_categoria=id_categoria,
        )
        est_map = {e.id: e for e in est_list}

        aprobados = [e for e in est_list if e.estado == EstadoEstablecimientoEnum.APROBADO]
        pendientes = [e for e in est_list if e.estado == EstadoEstablecimientoEnum.PENDIENTE]

        total_habs = 0
        habs_ocupadas = 0
        for est in aprobados:
            habs = self._hab_repo.list_by_establecimiento(est.id)
            total_habs += len(habs)
            habs_ocupadas += sum(1 for h in habs if h.estado == EstadoHabitacionEnum.OCUPADA)

        por_fecha: dict[date, dict[str, int]] = defaultdict(
            lambda: {
                "ingresos": 0,
                "salidas": 0,
                "permanencias": 0,
                "nacionales": 0,
                "extranjeros": 0,
            }
        )
        por_mes: dict[str, dict[str, int]] = defaultdict(
            lambda: {
                "ingresos": 0,
                "salidas": 0,
                "permanencias": 0,
                "nacionales": 0,
                "extranjeros": 0,
            }
        )
        nac_stats: dict[str, dict[str, Any]] = {}
        dept_bolivia: dict[str, int] = defaultdict(int)
        tipo_stats: dict[str, dict[str, int]] = defaultdict(
            lambda: {"ingresos": 0, "permanencias": 0}
        )

        total_ing = 0
        total_sal = 0
        total_perm = 0
        total_nal = 0
        total_ext = 0
        partes_sm = 0

        for parte in partes:
            if parte.sin_movimiento:
                partes_sm += 1
            est = est_map.get(parte.id_establecimiento)
            tipo_nombre = (
                tipos_map[est.id_tipoestablecimiento].tipo_establecimiento
                if est and est.id_tipoestablecimiento in tipos_map
                else "Otros"
            )
            periodo_mes = f"{parte.fecha.year}-{parte.fecha.month:02d}"

            for det in parte.detalles:
                bucket = por_fecha[parte.fecha]
                bucket_mes = por_mes[periodo_mes]

                if det.tipo_movimiento == TipoMovimientoEnum.SALIO:
                    total_sal += 1
                    bucket["salidas"] += 1
                    bucket_mes["salidas"] += 1
                    continue

                nac = nacs_map.get(det.id_nacionalidad) if det.id_nacionalidad else None
                es_nal = self._es_bolivia(nac)
                codigo = nac.codificacion.upper() if nac else "OTRO"
                nombre_nac = nac.nacionalidad if nac else "Otros"

                if codigo not in nac_stats:
                    nac_stats[codigo] = {
                        "codigo": codigo,
                        "nacionalidad": nombre_nac,
                        "ingresos": 0,
                        "permanencias": 0,
                    }

                if es_nal:
                    total_nal += 1
                    bucket["nacionales"] += 1
                    bucket_mes["nacionales"] += 1
                    if det.procedencia:
                        dept_bolivia[det.procedencia] += 1
                else:
                    total_ext += 1
                    bucket["extranjeros"] += 1
                    bucket_mes["extranjeros"] += 1

                if det.tipo_movimiento == TipoMovimientoEnum.LLEGO:
                    total_ing += 1
                    bucket["ingresos"] += 1
                    bucket_mes["ingresos"] += 1
                    nac_stats[codigo]["ingresos"] += 1
                    tipo_stats[tipo_nombre]["ingresos"] += 1
                elif det.tipo_movimiento == TipoMovimientoEnum.PERMANECE:
                    total_perm += 1
                    bucket["permanencias"] += 1
                    bucket_mes["permanencias"] += 1
                    nac_stats[codigo]["permanencias"] += 1
                    tipo_stats[tipo_nombre]["permanencias"] += 1

        total_origen = total_nal + total_ext
        kpis = KpisResumenAdmin(
            total_establecimientos_aprobados=len(aprobados),
            total_solicitudes_pendientes=len(pendientes),
            total_habitaciones=total_habs,
            habitaciones_ocupadas=habs_ocupadas,
            habitaciones_libres=max(0, total_habs - habs_ocupadas),
            tasa_ocupacion_porcentaje=_porcentaje(habs_ocupadas, total_habs),
            total_ingresos=total_ing,
            total_salidas=total_sal,
            total_permanencias=total_perm,
            total_nacionales=total_nal,
            total_extranjeros=total_ext,
            porcentaje_extranjeros=_porcentaje(total_ext, total_origen),
            partes_enviadas=len(partes),
            partes_sin_movimiento=partes_sm,
        )

        barras_fecha = [
            SerieMovimientoDiario(fecha=f, **vals) for f, vals in sorted(por_fecha.items())
        ]

        lineas_diaria = [
            LineaAfluenciaDiaria(
                fecha=f,
                nacionales=vals["nacionales"],
                extranjeros=vals["extranjeros"],
                total=vals["nacionales"] + vals["extranjeros"],
            )
            for f, vals in sorted(por_fecha.items())
        ]

        lineas_mensual = [
            LineaTendenciaMensual(periodo=mes, **vals) for mes, vals in sorted(por_mes.items())
        ]

        torta_origen = _build_torta(
            {"Nacionales (Bolivia)": total_nal, "Extranjeros": total_ext}
            if total_origen > 0
            else {}
        )
        torta_dept = _build_torta(dept_bolivia)

        barras_nac = sorted(
            [
                BarraNacionalidad(
                    codigo=s["codigo"],
                    nacionalidad=s["nacionalidad"],
                    ingresos=s["ingresos"],
                    permanencias=s["permanencias"],
                    total=s["ingresos"] + s["permanencias"],
                )
                for s in nac_stats.values()
            ],
            key=lambda x: (-x.total, x.nacionalidad),
        )[:15]

        conteo_est_por_tipo: dict[str, int] = defaultdict(int)
        for est in aprobados:
            t_nom = (
                tipos_map[est.id_tipoestablecimiento].tipo_establecimiento
                if est.id_tipoestablecimiento in tipos_map
                else "Otros"
            )
            conteo_est_por_tipo[t_nom] += 1

        barras_tipo = sorted(
            [
                BarraTipoEstablecimiento(
                    tipo_establecimiento=t_nom,
                    establecimientos=conteo_est_por_tipo[t_nom],
                    ingresos=tipo_stats[t_nom]["ingresos"],
                    permanencias=tipo_stats[t_nom]["permanencias"],
                    total_movimientos=tipo_stats[t_nom]["ingresos"]
                    + tipo_stats[t_nom]["permanencias"],
                )
                for t_nom in set(conteo_est_por_tipo.keys()) | set(tipo_stats.keys())
            ],
            key=lambda x: (-x.total_movimientos, x.tipo_establecimiento),
        )

        return DashboardAdminResponse(
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            kpis=kpis,
            barras_movimientos_por_fecha=barras_fecha,
            torta_origen_huespedes=torta_origen,
            torta_departamentos_bolivia=torta_dept,
            barras_top_nacionalidades=barras_nac,
            barras_por_tipo_establecimiento=barras_tipo,
            lineas_afluencia_diaria=lineas_diaria,
            lineas_tendencia_mensual=lineas_mensual,
        )

    def movimientos(
        self,
        *,
        fecha_inicio: date | None = None,
        fecha_fin: date | None = None,
        id_establecimiento: int | None = None,
    ) -> ReporteMovimientosResponse:
        dash = self.dashboard(
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            id_establecimiento=id_establecimiento,
        )
        return ReporteMovimientosResponse(
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            id_establecimiento=id_establecimiento,
            total_ingresos=dash.kpis.total_ingresos,
            total_salidas=dash.kpis.total_salidas,
            total_permanencias=dash.kpis.total_permanencias,
            serie_diaria=dash.barras_movimientos_por_fecha,
        )

    def afluencia_origen(
        self,
        *,
        fecha_inicio: date | None = None,
        fecha_fin: date | None = None,
        id_establecimiento: int | None = None,
    ) -> ReporteAfluenciaOrigenResponse:
        _, partes, _, _ = self._filtrar_contexto(
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            id_establecimiento=id_establecimiento,
        )
        estados_civiles: dict[str, int] = defaultdict(int)
        for p in partes:
            for d in p.detalles:
                if d.tipo_movimiento == TipoMovimientoEnum.LLEGO and d.estado_civil is not None:
                    estados_civiles[d.estado_civil.value] += 1

        dash = self.dashboard(
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            id_establecimiento=id_establecimiento,
        )
        return ReporteAfluenciaOrigenResponse(
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            torta_origen=dash.torta_origen_huespedes,
            torta_departamentos_bolivia=dash.torta_departamentos_bolivia,
            torta_estados_civiles=_build_torta(estados_civiles),
            barras_nacionalidades=dash.barras_top_nacionalidades,
        )

    def lineas(
        self,
        *,
        fecha_inicio: date | None = None,
        fecha_fin: date | None = None,
        id_establecimiento: int | None = None,
    ) -> ReporteLineasResponse:
        dash = self.dashboard(
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            id_establecimiento=id_establecimiento,
        )
        return ReporteLineasResponse(
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            afluencia_diaria=dash.lineas_afluencia_diaria,
            tendencia_mensual=dash.lineas_tendencia_mensual,
        )
