from typing import Optional
from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from config.conexion import get_session
from services.rol_service import RolService

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/roles")
async def listar_roles_view(
    request: Request,
    error: Optional[str] = None,
    session: Session = Depends(get_session),
):
    service = RolService(session)
    roles = service.listar_roles()

    return templates.TemplateResponse(
        "tabla_rol.html",
        {
            "request": request,
            "roles": roles,
            "error_msg": error,
        },
    )


@router.post("/roles/agregar")
async def agregar_rol_post(
    nombre: str = Form(...),
    descripcion: Optional[str] = Form(None),
    soloLectura: Optional[str] = Form("0"),
    session: Session = Depends(get_session),
):
    service = RolService(session)
    es_solo_lectura = soloLectura in ("1", "on", "true", "True")
    creado = service.crear_rol(
        nombre=nombre,
        descripcion=descripcion,
        solo_lectura=es_solo_lectura,
    )
    if not creado:
        return RedirectResponse("/roles?error=Ya+existe+un+rol+con+ese+nombre", status_code=303)
    return RedirectResponse("/roles", status_code=303)


@router.post("/roles/editar")
async def editar_rol_post(
    idRol: int = Form(...),
    nombre: str = Form(...),
    descripcion: Optional[str] = Form(None),
    soloLectura: Optional[str] = Form("0"),
    activo: Optional[str] = Form("1"),
    session: Session = Depends(get_session),
):
    service = RolService(session)
    es_activo = activo in ("1", "on", "true", "True")
    es_solo_lectura = soloLectura in ("1", "on", "true", "True")
    service.actualizar_rol(
        id_rol=idRol,
        nombre=nombre,
        descripcion=descripcion,
        solo_lectura=es_solo_lectura,
        activo=es_activo,
    )
    return RedirectResponse("/roles", status_code=303)


@router.delete("/roles/{idRol}")
async def eliminar_rol_delete(
    idRol: int,
    session: Session = Depends(get_session),
):
    service = RolService(session)
    res = service.eliminar_rol(idRol)
    if res == "no existe":
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"error": "Rol no encontrado."})
    if res == "protegido":
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"error": "No se puede eliminar el rol ADMIN porque es el rol base del sistema."},
        )
    if res == "relacionado":
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"error": "No se puede eliminar el rol porque tiene permisos de usuarios asignados."},
        )
    return JSONResponse(status_code=status.HTTP_200_OK, content={"message": "Rol eliminado exitosamente."})
