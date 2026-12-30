"""Pruebas unitarias de gestión de Administradores (/admins) y Reportes Estadísticos (/reportes)."""

from datetime import date

from app.core.enums import (
    EstadoCivilEnum,
    EstadoEstablecimientoEnum,
    EstadoHabitacionEnum,
    EstadoParteDiariaEnum,
    EstadoUsuarioEnum,
    RolEnum,
    TipoMovimientoEnum,
)
from tests.conftest import ADMIN_PASSWORD, FakeContainer


def _headers(client, correo: str, password: str = ADMIN_PASSWORD) -> dict[str, str]:
    tok = client.post(
        "/api/v1/auth/login",
        json={"correo": correo, "password": password},
    ).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_gestion_multiples_administradores_y_anti_autodeshabilitacion(client):
    h_admin1 = _headers(client, "admin@sidh.gob.bo")

    # 1. Admin inicial registra a Admin 2
    c2 = client.post(
        "/api/v1/admins",
        headers=h_admin1,
        json={"correo": "admin2@sidh.gob.bo", "password": "AdminDos#2026!Secure"},
    )
    assert c2.status_code == 201
    admin2_id = c2.json()["id"]
    assert c2.json()["rol"] == "ADMIN"
    assert c2.json()["estado"] == "ACTIVO"

    # 2. Admin 2 inicia sesión y registra a Admin 3
    h_admin2 = _headers(client, "admin2@sidh.gob.bo", "AdminDos#2026!Secure")
    c3 = client.post(
        "/api/v1/admins",
        headers=h_admin2,
        json={"correo": "admin3@sidh.gob.bo", "password": "AdminTres#2026!Secure"},
    )
    assert c3.status_code == 201
    admin3_id = c3.json()["id"]

    # 3. Listar administradores devuelve los 3
    lista = client.get("/api/v1/admins", headers=h_admin2)
    assert lista.status_code == 200
    assert len(lista.json()) == 3

    # 4. Admin 2 no puede suspenderse a sí mismo -> 422
    self_susp = client.patch(
        f"/api/v1/admins/{admin2_id}/estado",
        headers=h_admin2,
        json={"estado": "SUSPENDIDO"},
    )
    assert self_susp.status_code == 422

    # 5. Admin 2 sí puede suspender a Admin 3
    susp3 = client.patch(
        f"/api/v1/admins/{admin3_id}/estado",
        headers=h_admin2,
        json={"estado": "SUSPENDIDO"},
    )
    assert susp3.status_code == 200
    assert susp3.json()["estado"] == "SUSPENDIDO"


def test_reportes_admin_barras_tortas_y_lineas(client, fakes: FakeContainer):
    pw_hash = fakes.auth.get_by_correo("admin@sidh.gob.bo").password_hash
    u_ger = fakes.auth.create_usuario(
        correo="ger.rep@hotel.bo",
        password_hash=pw_hash,
        rol=RolEnum.GERENTE_PROPIETARIO,
        estado=EstadoUsuarioEnum.ACTIVO,
    )
    ger = fakes.establecimientos.create_gerente(
        id_usuario=u_ger.id,
        nombres="Luis",
        ap_paterno="Morales",
        ap_materno="Velez",
        ci="990001",
        celular="75423974",
        correo=u_ger.correo,
    )
    est = fakes.establecimientos.create_establecimiento(
        nombre="HOTEL EDEN",
        direccion="Calle Bolívar 100",
        coordenadas="-17.96,-67.11",
        contacto="25210672",
        id_categoria=1,  # 5 estrellas
        id_tipoestablecimiento=1,  # Hotel
        id_gerentepropietario=ger.id,
        estado=EstadoEstablecimientoEnum.APROBADO,
    )
    h1 = fakes.habitaciones.create_habitacion_establecimiento(
        id_establecimiento=est.id, id_tipohabitacion=1, nro_pieza="101", capacidad_maxima=2
    )
    h1.estado = EstadoHabitacionEnum.OCUPADA
    h1.ocupantes_actuales = 1
    fakes.habitaciones.create_habitacion_establecimiento(
        id_establecimiento=est.id, id_tipohabitacion=2, nro_pieza="102", capacidad_maxima=3
    )

    fakes.partes.create_parte_con_detalles(
        id_establecimiento=est.id,
        fecha=date(2026, 12, 10),
        sin_movimiento=False,
        observaciones=None,
        registrado_por=u_ger.id,
        estado=EstadoParteDiariaEnum.ENVIADA,
        detalles_data=[
            {
                "tipo_movimiento": TipoMovimientoEnum.LLEGO,
                "nombre_completo": "Juan Bolivia",
                "procedencia": "La Paz",
                "nro_ci_pasaporte": "1111111",
                "edad": 30,
                "estado_civil": EstadoCivilEnum.SOLTERO,
                "id_habitacionestablecimiento": h1.id,
                "id_nacionalidad": 1,  # BOL
                "id_profesion": 1,
            },
            {
                "tipo_movimiento": TipoMovimientoEnum.LLEGO,
                "nombre_completo": "Mateo Argentina",
                "procedencia": "Salta",
                "nro_ci_pasaporte": "ARG12345",
                "edad": 40,
                "estado_civil": EstadoCivilEnum.CASADO,
                "id_habitacionestablecimiento": h1.id,
                "id_nacionalidad": 2,  # ARG
                "id_profesion": 2,
            },
            {
                "tipo_movimiento": TipoMovimientoEnum.PERMANECE,
                "nombre_completo": "Ana Bolivia",
                "procedencia": "Oruro",
                "id_habitacionestablecimiento": h1.id,
                "id_nacionalidad": 1,  # BOL
            },
            {
                "tipo_movimiento": TipoMovimientoEnum.SALIO,
                "nombre_completo": "Saliente Uno",
                "id_habitacionestablecimiento": h1.id,
            },
        ],
    )

    h_admin = _headers(client, "admin@sidh.gob.bo")
    h_ger = _headers(client, "ger.rep@hotel.bo")

    # No-admin no puede acceder a /reportes -> 403
    assert client.get("/api/v1/reportes/dashboard", headers=h_ger).status_code == 403

    # Dashboard consolidado
    dash = client.get(
        "/api/v1/reportes/dashboard",
        params={"fecha_inicio": "2026-12-01", "fecha_fin": "2026-12-31"},
        headers=h_admin,
    )
    assert dash.status_code == 200
    d = dash.json()
    assert d["kpis"]["total_ingresos"] == 2
    assert d["kpis"]["total_salidas"] == 1
    assert d["kpis"]["total_permanencias"] == 1
    assert d["kpis"]["total_nacionales"] == 2
    assert d["kpis"]["total_extranjeros"] == 1
    assert d["kpis"]["tasa_ocupacion_porcentaje"] == 50.0
    assert len(d["barras_movimientos_por_fecha"]) == 1
    assert len(d["torta_origen_huespedes"]) == 2
    assert len(d["lineas_afluencia_diaria"]) == 1
    assert d["lineas_afluencia_diaria"][0]["nacionales"] == 2
    assert d["lineas_afluencia_diaria"][0]["extranjeros"] == 1
    assert d["lineas_tendencia_mensual"][0]["periodo"] == "2026-12"
    assert d["lineas_tendencia_mensual"][0]["ingresos"] == 2

    # Endpoints específicos
    assert client.get("/api/v1/reportes/movimientos", headers=h_admin).status_code == 200
    assert client.get("/api/v1/reportes/afluencia-origen", headers=h_admin).status_code == 200
    assert client.get("/api/v1/reportes/lineas", headers=h_admin).status_code == 200
