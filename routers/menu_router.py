from typing import List, Optional
from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from config.conexion import get_session
from services.menu_service import MenuService
from services.oficina_service import OficinaService
from services.rol_service import RolService
from services.usuario_service import UsuarioService

router = APIRouter()
templates = Jinja2Templates(directory="templates")


# =========================================================================
# ABM DE OPCIONES DE MENÚ (AGRUPADO POR OFICINA)
# =========================================================================
@router.get("/menus")
async def listar_menus_view(
    request: Request,
    idOficina: Optional[int] = None,
    error: Optional[str] = None,
    session: Session = Depends(get_session),
):
    menu_service = MenuService(session)
    ofi_service = OficinaService(session)

    oficinas = ofi_service.listar_oficinas(solo_activas=True)
    grupos_oficina, menus_sin_oficina, mapa_ofis_objs, mapa_ofis_ids = (
        menu_service.agrupar_menus_por_oficina(oficinas, filtro_oficina=idOficina)
    )
    proximo_orden = menu_service.obtener_proximo_orden()

    return templates.TemplateResponse(
        "tabla_menu.html",
        {
            "request": request,
            "oficinas": oficinas,
            "filtro_oficina": idOficina,
            "grupos_oficina": grupos_oficina,
            "menus_sin_oficina": menus_sin_oficina,
            "mapa_ofis_objs": mapa_ofis_objs,
            "mapa_ofis_ids": mapa_ofis_ids,
            "proximo_orden": proximo_orden,
            "error_msg": error,
        },
    )


@router.post("/menus/agregar")
async def agregar_menu_post(
    titulo: str = Form(...),
    ruta: str = Form(...),
    icono: str = Form("fa-solid fa-circle-dot"),
    orden: int = Form(1),
    oficinasSeleccionadas: List[int] = Form([]),
    session: Session = Depends(get_session),
):
    service = MenuService(session)
    creado = service.crear_menu(
        titulo=titulo,
        ruta=ruta,
        icono=icono,
        orden=orden,
        ids_oficinas=oficinasSeleccionadas,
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
    orden: int = Form(1),
    oficinasSeleccionadas: List[int] = Form([]),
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
        orden=orden,
        ids_oficinas=oficinasSeleccionadas,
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
# MATRIZ DE PERMISOS POR USUARIO (UsuarioMenu sobre los menús de su Oficina)
# =========================================================================
@router.get("/permisos-menu")
async def permisos_menu_view(
    request: Request,
    idOficina: Optional[int] = None,
    idUsuario: Optional[int] = None,
    ok: Optional[str] = None,
    session: Session = Depends(get_session),
):
    ofi_service = OficinaService(session)
    usr_service = UsuarioService(session)
    rol_service = RolService(session)
    menu_service = MenuService(session)

    oficinas = ofi_service.listar_oficinas(solo_activas=True)
    roles = rol_service.listar_roles(solo_activos=True)

    # Si llega idUsuario directo (por ejemplo desde el botón Permisos de /usuarios), inferir su oficina
    oficina_sel = idOficina
    usuario_sel_obj = None
    if idUsuario:
        usuario_sel_obj = usr_service.obtener_por_id(idUsuario)
        if usuario_sel_obj and not oficina_sel:
            oficina_sel = usuario_sel_obj.idOficina

    if not oficina_sel and oficinas:
        oficina_sel = oficinas[0].idOficina

    usuarios_oficina = usr_service.listar_usuarios_por_oficina(oficina_sel) if oficina_sel else []
    ids_usuarios_oficina = {u.idUsuario for u in usuarios_oficina}

    # Si el usuario elegido no pertenece a la oficina seleccionada, tomar el primero de esa oficina
    usuario_sel = (
        idUsuario
        if idUsuario and idUsuario in ids_usuarios_oficina
        else (usuarios_oficina[0].idUsuario if usuarios_oficina else None)
    )

    menus_oficina = menu_service.listar_menus_de_oficina(oficina_sel, solo_activos=True) if oficina_sel else []
    roles_asignados = menu_service.obtener_mapa_roles_usuario(usuario_sel) if usuario_sel else {}
    oficina_sel_obj = next((o for o in oficinas if o.idOficina == oficina_sel), None)

    return templates.TemplateResponse(
        "permisos_menu.html",
        {
            "request": request,
            "oficinas": oficinas,
            "oficina_sel": oficina_sel,
            "oficina_sel_obj": oficina_sel_obj,
            "usuarios_oficina": usuarios_oficina,
            "usuario_sel": usuario_sel,
            "menus": menus_oficina,
            "roles": roles,
            "roles_asignados": roles_asignados,
            "guardado_ok": ok == "1",
        },
    )


@router.post("/permisos-menu/guardar")
async def guardar_permisos_menu_post(
    request: Request,
    session: Session = Depends(get_session),
):
    form = await request.form()
    id_oficina = int(form.get("idOficina"))
    id_usuario = int(form.get("idUsuario"))

    permisos = {}
    for key, val in form.items():
        if key.startswith("rol_menu_") and val and str(val).strip().isdigit():
            id_menu = int(key.replace("rol_menu_", ""))
            permisos[id_menu] = int(val)

    menu_service = MenuService(session)
    menu_service.guardar_permisos_usuario(id_usuario, id_oficina, permisos)
    return RedirectResponse(
        f"/permisos-menu?idOficina={id_oficina}&idUsuario={id_usuario}&ok=1",
        status_code=303,
    )
