# Copyright © 2026 Leonardo Aguilar Martínez. Todos los derechos reservados. Ver LICENSE.
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..services import accounts, clinic, gcal
from ..utils import COLOR_RE, hash_password, to_float, valid_data_image, verify_password
from ..web import admin_user, current_user, flash, redirect, render

router = APIRouter(prefix="/configuracion")


@router.get("")
def settings(request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return render(request, "settings.html", db, user,
                  doctors=db.scalars(select(User).order_by(User.id)).all(),
                  clinic=clinic.current(), clinic_fields=clinic.FIELDS, titles=accounts.TITLES,
                  gcal_api=gcal.api_enabled(), sa_email=gcal.service_account_email())


@router.post("/perfil")
async def profile(request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    f = await request.form()
    user.phone = str(f.get("phone", "")).strip()[:20]
    color = str(f.get("color") or "")
    if COLOR_RE.match(color):
        user.color = color
    user.cedula = str(f.get("cedula", "")).strip()[:20]
    user.cedula_especialidad = str(f.get("cedula_especialidad", "")).strip()[:20]
    user.universidad = str(f.get("universidad", "")).strip()[:120]
    db.commit()
    flash(request, "Perfil actualizado.")
    return redirect("/configuracion")


@router.post("/google")
async def google_calendar(request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    f = await request.form()
    user.gcal_calendar_id = str(f.get("gcal_calendar_id", "")).strip()[:255]
    db.commit()
    flash(request, "Google Calendar vinculado." if user.gcal_calendar_id else "Google Calendar desvinculado.")
    return redirect("/configuracion#google")


@router.post("/reparto")
async def split(request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    f = await request.form()
    doctors = db.scalars(select(User).order_by(User.id)).all()
    values = {d.id: to_float(f.get(f"pct_{d.id}")) for d in doctors}
    if any(v < 0 or v > 100 for v in values.values()) or abs(sum(values.values()) - 100) > 0.01:
        flash(request, "Los porcentajes deben sumar 100%.", "error")
        return redirect("/configuracion")
    for d in doctors:
        d.shared_expense_pct = values[d.id]
    db.commit()
    flash(request, "Reparto de gastos compartidos actualizado.")
    return redirect("/configuracion")


@router.post("/password")
async def password(request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    f = await request.form()
    new, confirm = str(f.get("new", "")), str(f.get("confirm", ""))
    if not verify_password(str(f.get("current", "")), user.password_hash):
        flash(request, "La contraseña actual no es correcta.", "error")
    elif accounts.password_error(new, user.username):
        flash(request, accounts.password_error(new, user.username), "error")
    elif new != confirm:
        flash(request, "La confirmación no coincide con la nueva contraseña.", "error")
    elif verify_password(new, user.password_hash):
        flash(request, "La nueva contraseña debe ser distinta de la actual.", "error")
    else:
        user.password_hash = hash_password(new)
        db.commit()
        flash(request, "Contraseña actualizada. Úsala la próxima vez que entres.")
    return redirect("/configuracion#seguridad")


@router.post("/consultorio")
async def clinic_data(request: Request, db: Session = Depends(get_db), user: User = Depends(admin_user)):
    clinic.save(db, await request.form())
    db.commit()
    clinic.load(db)
    flash(request, "Datos del consultorio actualizados.")
    return redirect("/configuracion#consultorio")


@router.post("/usuarios")
async def add_user(request: Request, db: Session = Depends(get_db), user: User = Depends(admin_user)):
    new, error = accounts.create_user(db, await request.form(), is_admin=False, shared_pct=0)
    if error:
        db.rollback()
        flash(request, error, "error")
    else:
        db.commit()
        flash(request, f"Usuario «{new.username}» creado. Ajusta el reparto de gastos si comparten alguno.")
    return redirect("/configuracion#usuarios")


@router.post("/usuarios/{uid}")
async def edit_user(uid: int, request: Request, db: Session = Depends(get_db), user: User = Depends(admin_user)):
    f = await request.form()
    target = db.get(User, uid)
    password_new = str(f.get("password") or "")
    if not target:
        flash(request, "Ese usuario no existe.", "error")
    elif password_new and accounts.password_error(password_new, target.username):
        flash(request, accounts.password_error(password_new, target.username), "error")
    else:
        target.can_inventory = bool(f.get("can_inventory"))
        if target.id != user.id:  # nadie puede quitarse el acceso a sí mismo
            target.active = bool(f.get("active"))
            if password_new:
                target.password_hash = hash_password(password_new)
        db.commit()
        flash(request, f"Usuario «{target.username}» actualizado.")
    return redirect("/configuracion#usuarios")


PHOTO_PREFIXES = ("data:image/jpeg;base64,", "data:image/png;base64,", "data:image/webp;base64,")
PHOTO_MAX = 400_000


@router.post("/foto")
async def photo(request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    f = await request.form()
    if f.get("quitar"):
        user.photo = ""
        db.commit()
        flash(request, "Foto eliminada.")
        return redirect("/configuracion#perfil")
    data = str(f.get("foto") or "")
    if not valid_data_image(data, PHOTO_PREFIXES, PHOTO_MAX):
        flash(request, "No se pudo leer la imagen. Prueba con una foto JPG o PNG.", "error")
        return redirect("/configuracion#perfil")
    user.photo = data
    db.commit()
    flash(request, "Foto actualizada.")
    return redirect("/configuracion#perfil")
