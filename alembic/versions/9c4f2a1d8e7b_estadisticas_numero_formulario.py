"""estadisticas_numero_formulario

Revision ID: 9c4f2a1d8e7b
Revises: 3a8a8febbae8
Create Date: 2026-12-29 18:25:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "9c4f2a1d8e7b"
down_revision: str | None = "3a8a8febbae8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "estadisticas_hoteleras",
        sa.Column("numero_formulario", sa.String(length=20), nullable=True),
    )
    op.create_index(
        op.f("ix_estadisticas_hoteleras_numero_formulario"),
        "estadisticas_hoteleras",
        ["numero_formulario"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_estadisticas_hoteleras_numero_formulario"),
        table_name="estadisticas_hoteleras",
    )
    op.drop_column("estadisticas_hoteleras", "numero_formulario")
