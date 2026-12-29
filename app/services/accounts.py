# Copyright © 2026 Leonardo Aguilar Martínez. Todos los derechos reservados. Ver LICENSE.
"""Alta de usuarios: la usan el asistente de instalación y Configuración > Usuarios."""
from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import User
from ..utils import hash_password

USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,49}$")
TITLES = ("Dra.", "Dr.", "")
COLORS = ("#418d96", "#6c4813", "#012880", "#a393be", "#6e9c45", "#8c2f39", "#0ea1d2", "#737a90")


def password_error(password: str, username: str) -> str | None:
    if len(password) < 10 or len(password) > 200 or password.lower() == username or password.isdigit():
        return "La contraseña debe tener al menos 10 caracteres, no ser solo números ni el usuario."
    return None


def _clean(form, key: str, size: int) -> str:
    return " ".join(str(form.get(key) or "").split())[:size]


def create_user(db: Session, form, *, is_admin: bool, shared_pct: float) -> tuple[User | None, str | None]:
    """Valida el formulario y agrega el usuario (sin commit). Devuelve (usuario, None) o (None, error)."""
    title = str(form.get("title") or "")
    title = title if title in TITLES else ""
    first, last = _clean(form, "first_name", 50), _clean(form, "last_name", 60)
    username = str(form.get("username") or "").strip().lower()
    password, confirm = str(form.get("password") or ""), str(form.get("confirm") or "")

    if not first or not last:
        return None, "Escribe el nombre y los apellidos."
    if not USERNAME_RE.match(username):
        return None, "El usuario debe tener de 3 a 50 caracteres: letras sin acento, números, punto, guion o guion bajo."
    error = password_error(password, username)
    if error:
        return None, error
    if password != confirm:
        return None, "Las contraseñas no coinciden."
    if db.scalar(select(User.id).where(User.username == username)):
        return None, f"El usuario «{username}» ya existe."

    n = len(db.scalars(select(User.id)).all())
    user = User(username=username, full_name=f"{title} {first} {last}".strip(), short_name=f"{title} {first}".strip(),
                specialty=_clean(form, "specialty", 80) or "Odontología general", password_hash=hash_password(password),
                color=COLORS[n % len(COLORS)], can_inventory=bool(form.get("can_inventory")),
                shared_expense_pct=shared_pct, is_admin=is_admin, active=True)
    db.add(user)
    db.flush()
    return user, None
