"""Esquemas Pydantic v2 para gestión de usuarios Administradores."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.enums import EstadoUsuarioEnum, RolEnum


class AdminCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correo: EmailStr
    password: str = Field(min_length=10, max_length=128)


class AdminEstadoUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    estado: EstadoUsuarioEnum


class AdminResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    correo: EmailStr
    rol: RolEnum
    estado: EstadoUsuarioEnum
    ultimo_acceso: datetime | None = None
    creado_en: datetime
