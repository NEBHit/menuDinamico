from typing import List, Optional
from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from config.conexion import get_session
from services.menu_service import MenuService
from services.oficina_service import OficinaService
from services.rol_service import RolService

router = APIRouter()
templates = Jinja2Templates(directory="templates")


# =========================================================================
# ABM DE OPCIONES DE MENÚ
# =========================================================================
@router.get("/menus")
async def listar_menus_view(
    request: Request,
    error: Optional[str] = None,
    session: Session = Depends(get_session),
):
    service = MenuService(session)
    menus = service.listar_menus()
    proximo_orden = service.obtener_proximo_orden()

    return templates.TemplateResponse(
        "tabla_menu.html",
        {
            "request": request,
            "menus": menus,
            "proximo_orden": proximo_orden,
            "error_msg": error,
        },
    )


@router.post("/menus/agregar")
async def agregar_menu_post(
    titulo: str = Form(...),
    ruta: str = Form(...),
    icono: str = Form("fa-solid fa-circle-dot"),
    grupo: str = Form("GESTIÓN"),
    orden: int = Form(1),
    session: Session = Depends(get_session),
):
    service = MenuService(session)
    creado = service.crear_menu(
        titulo=titulo,
        ruta=ruta,
        icono=icono,
        grupo=grupo,
        orden=orden,
    )
    if not creado:
        return RedirectResponse("/menus?error=Ya+existe+una+opción+de+menú+con+esa+ruta", status_code=303)
    return RedirectResponse("/menus", status_code=303)


@router.post("/menus/editar")
async def editar_menu_post(
    idMenu: int = Form(...),
    titulo: str = Form(...),
    ruta: str = Form(...),
    icono: str = Form("fa-solid fa-circle-dot"),
    grupo: str = Form("GESTIÓN"),
    orden: int = Form(1),
    activo: Optional[str] = Form("1"),
    session: Session = Depends(get_session),
):
    service = MenuService(session)
    es_activo = activo in ("1", "on", "true", "True")
    service.actualizar_menu(
        id_menu=idMenu,
        titulo=titulo,
        ruta=ruta,
        icono=icono,
        grupo=grupo,
        orden=orden,
        activo=es_activo,
    )
    return RedirectResponse("/menus", status_code=303)


@router.delete("/menus/{idMenu}")
async def eliminar_menu_delete(
    idMenu: int,
    session: Session = Depends(get_session),
):
    service = MenuService(session)
    res = service.eliminar_menu(idMenu)
    if res == "no existe":
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"error": "Opción de menú no encontrada."})
    if res != "exito":
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"error": "No se pudo eliminar la opción de menú."},
        )
    return JSONResponse(status_code=status.HTTP_200_OK, content={"message": "Opción de menú eliminada exitosamente."})


# =========================================================================
# MATRIZ DE PERMISOS: ASIGNACIÓN DE MENÚ POR OFICINA Y ROL (OficinaMenu)
# =========================================================================
@router.get("/permisos-menu")
async def permisos_menu_view(
    request: Request,
    idOficina: Optional[int] = None,
    idRol: Optional[int] = None,
    ok: Optional[str] = None,
    session: Session = Depends(get_session),
):
    ofi_service = OficinaService(session)
    rol_service = RolService(session)
    menu_service = MenuService(session)

    oficinas = ofi_service.listar_oficinas(solo_activas=True)
    roles = rol_service.listar_roles(solo_activos=True)
    menus = menu_service.listar_menus(solo_activos=True)

    oficina_sel = idOficina or (oficinas[0].idOficina if oficinas else None)
    rol_sel = idRol or (roles[0].idRol if roles else 1)

    ids_asignados = []
    if oficina_sel and rol_sel:
        ids_asignados = menu_service.obtener_ids_asignados(oficina_sel, rol_sel)

    return templates.TemplateResponse(
        "permisos_menu.html",
        {
            "request": request,
            "oficinas": oficinas,
            "roles": roles,
            "menus": menus,
            "oficina_sel": oficina_sel,
            "rol_sel": rol_sel,
            "ids_asignados": ids_asignados,
            "guardado_ok": ok == "1",
        },
    )


@router.post("/permisos-menu/guardar")
async def guardar_permisos_menu_post(
    idOficina: int = Form(...),
    idRol: int = Form(1),
    menusSeleccionados: List[int] = Form([]),
    session: Session = Depends(get_session),
):
    menu_service = MenuService(session)
    menu_service.guardar_permisos_oficina_rol(idOficina, idRol, menusSeleccionados)
    return RedirectResponse(
        f"/permisos-menu?idOficina={idOficina}&idRol={idRol}&ok=1",
        status_code=303,
    )
