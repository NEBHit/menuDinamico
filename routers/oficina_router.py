from typing import Optional
from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from config.conexion import get_session
from services.oficina_service import PALETA_COLORES_OFICINA, OficinaService

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/oficinas")
async def listar_oficinas_view(
    request: Request,
    error: Optional[str] = None,
    session: Session = Depends(get_session),
):
    service = OficinaService(session)
    oficinas = service.listar_oficinas()

    return templates.TemplateResponse(
        "tabla_oficina.html",
        {
            "request": request,
            "oficinas": oficinas,
            "proximo_color": service.sugerir_proximo_color(),
            "paleta_colores": PALETA_COLORES_OFICINA,
            "error_msg": error,
        },
    )


@router.post("/oficinas/agregar")
async def agregar_oficina_post(
    nombre: str = Form(...),
    descripcion: Optional[str] = Form(None),
    color: Optional[str] = Form(None),
    session: Session = Depends(get_session),
):
    service = OficinaService(session)
    creada = service.crear_oficina(nombre=nombre, descripcion=descripcion, color=color)
    if not creada:
        return RedirectResponse("/oficinas?error=Ya+existe+una+oficina+con+ese+nombre", status_code=303)
    return RedirectResponse("/oficinas", status_code=303)


@router.post("/oficinas/editar")
async def editar_oficina_post(
    request: Request,
    idOficina: int = Form(...),
    nombre: str = Form(...),
    descripcion: Optional[str] = Form(None),
    color: Optional[str] = Form(None),
    activo: Optional[str] = Form("1"),
    session: Session = Depends(get_session),
):
    service = OficinaService(session)
    es_activo = activo in ("1", "on", "true", "True")
    actualizada = service.actualizar_oficina(
        id_oficina=idOficina,
        nombre=nombre,
        descripcion=descripcion,
        color=color,
        activo=es_activo,
    )
    if actualizada and request.session.get("id_oficina") == actualizada.idOficina:
        request.session["oficina_nombre"] = actualizada.nombre
        request.session["oficina_color"] = actualizada.color
    return RedirectResponse("/oficinas", status_code=303)


@router.delete("/oficinas/{idOficina}")
async def eliminar_oficina_delete(
    idOficina: int,
    session: Session = Depends(get_session),
):
    service = OficinaService(session)
    res = service.eliminar_oficina(idOficina)
    if res == "no existe":
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"error": "Oficina no encontrada."})
    if res == "protegida":
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"error": "No se puede eliminar la oficina SISTEMAS porque es la oficina administradora."},
        )
    if res == "relacionado":
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"error": "No se puede eliminar la oficina porque tiene usuarios asignados."},
        )
    return JSONResponse(status_code=status.HTTP_200_OK, content={"message": "Oficina eliminada exitosamente."})
