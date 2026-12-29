# Copyright © 2026 Leonardo Aguilar Martínez. Todos los derechos reservados. Ver LICENSE.
"""Datos del consultorio: se capturan en la app (instalación y Configuración) y se guardan en la base.

Al arrancar y al guardar se copian a `config.CLINIC_*`, de donde los leen plantillas, mensajes y documentos.
La app corre con un solo proceso de uvicorn, así que todos ven el cambio al momento.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import config
from ..models import ClinicSetting

# campo del formulario -> (atributo de config, largo máximo, etiqueta)
FIELDS = {
    "name": ("CLINIC_NAME", 120, "Nombre del consultorio"),
    "razon_social": ("CLINIC_RAZON_SOCIAL", 160, "Razón social"),
    "address": ("CLINIC_ADDRESS", 255, "Dirección"),
    "city": ("CLINIC_CITY", 80, "Ciudad"),
    "phone": ("CLINIC_PHONE", 20, "Teléfono"),
    "licencia": ("CLINIC_LICENCIA", 80, "Aviso de funcionamiento / licencia sanitaria"),
    "responsable": ("CLINIC_RESPONSABLE", 120, "Responsable sanitario"),
    "responsable_cedula": ("CLINIC_RESPONSABLE_CEDULA", 20, "Cédula del responsable sanitario"),
}


def load(db: Session) -> None:
    """Lo guardado en la app tiene prioridad sobre las variables de entorno."""
    for row in db.scalars(select(ClinicSetting)).all():
        if row.key in FIELDS:
            setattr(config, FIELDS[row.key][0], row.value)


def save(db: Session, form) -> None:
    """Guarda los campos presentes en el formulario (sin commit). El nombre nunca queda vacío."""
    for key, (_, size, _label) in FIELDS.items():
        if key not in form:
            continue
        value = " ".join(str(form.get(key) or "").split())[:size]
        if key == "name" and not value:
            continue
        row = db.get(ClinicSetting, key)
        if row:
            row.value = value
        else:
            db.add(ClinicSetting(key=key, value=value))
    db.flush()


def current() -> dict[str, str]:
    return {key: getattr(config, attr) for key, (attr, _, _label) in FIELDS.items()}
