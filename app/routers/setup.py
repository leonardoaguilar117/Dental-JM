# Copyright © 2026 Leonardo Aguilar Martínez. Todos los derechos reservados. Ver LICENSE.
"""Instalación: la primera vez (base sin usuarios) se captura el consultorio y se crea la cuenta administradora.

En producción pide un código que solo aparece en el log del servidor: así, quien encuentre la dirección antes
que el dueño no puede quedarse con la instalación.
"""
import hmac
import logging
import os
import secrets
import threading

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import User
from ..services import accounts, clinic
from ..web import flash, redirect, render

router = APIRouter()
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sin 0/O ni 1/I
_code = os.getenv("SETUP_CODE", "").strip() or "".join(secrets.choice(_ALPHABET) for _ in range(12))
_lock = threading.Lock()


def needs_setup(db: Session) -> bool:
    return db.scalar(select(User.id).limit(1)) is None


def announce() -> None:
    """Se llama al arrancar si la base no tiene usuarios."""
    log = logging.getLogger("odontrick")
    if not config.IS_PRODUCTION:
        log.info("Instalación pendiente: abre /instalar en el navegador.")
    elif os.getenv("SETUP_CODE", "").strip():
        log.info("Instalación pendiente: abre /instalar y usa el código que definiste en SETUP_CODE.")
    else:
        log.info("Instalación pendiente: abre /instalar y usa este código: %s", _code)


@router.get("/instalar")
def setup_form(request: Request, db: Session = Depends(get_db)):
    if not needs_setup(db):
        return redirect("/login")
    return render(request, "setup.html", db, None, need_code=config.IS_PRODUCTION, f={}, titles=accounts.TITLES)


@router.post("/instalar")
async def setup(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    with _lock:  # dos envíos simultáneos no pueden crear dos administradores
        if not needs_setup(db):
            return redirect("/login")
        error = None
        if config.IS_PRODUCTION and not hmac.compare_digest(
                str(form.get("code") or "").strip().upper().encode(), _code.upper().encode()):
            error = "El código de instalación no es correcto. Búscalo en el log del servidor."
        elif not str(form.get("name") or "").strip():
            error = "Escribe el nombre del consultorio."
        user = None
        if not error:
            user, error = accounts.create_user(db, form, is_admin=True, shared_pct=100)
        if error:
            db.rollback()
            flash(request, error, "error")
            keep = {k: str(v) for k, v in form.items() if k not in ("password", "confirm", "code")}
            return render(request, "setup.html", db, None, need_code=config.IS_PRODUCTION, f=keep,
                          titles=accounts.TITLES)
        clinic.save(db, form)
        db.commit()
        clinic.load(db)
    request.session.clear()
    request.session["uid"] = user.id
    flash(request, "Instalación completa. Ya puedes registrar a tus pacientes.")
    return redirect("/")
