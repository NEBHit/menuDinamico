from fastapi import Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session
from starlette.middleware.base import BaseHTTPMiddleware

from config.conexion import engine
from services.menu_service import MenuService

PUBLIC_PATHS = (
    "/login",
    "/logout",
    "/static",
    "/favicon.ico",
    "/captcha",
    "/cambiar-clave",
    "/recuperar-clave",
)

# Rutas internas siempre permitidas para cualquier usuario autenticado
BASE_AUTH_PATHS = (
    "/",
    "/inicio",
    "/acceso-denegado",
)


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # 1. Rutas públicas
        if path.startswith(PUBLIC_PATHS):
            request.state.menu_grupos = {}
            request.state.rutas_permitidas = []
            return await call_next(request)

        # 2. Requiere sesión iniciada con Oficina y Rol
        user = request.session.get("user")
        user_id = request.session.get("user_id")
        id_oficina = request.session.get("id_oficina")
        id_rol = request.session.get("id_rol")

        if not user or not user_id or not id_oficina or not id_rol:
            request.session.clear()
            return RedirectResponse("/login", status_code=302)

        # 3. Cargar menú dinámico en tiempo real desde OficinaMenu según (idOficina, idRol)
        with Session(engine) as session:
            menu_service = MenuService(session)
            menu_grupos = menu_service.agrupar_menus_usuario(int(id_oficina), int(id_rol))

        rutas_permitidas = []
        for items in menu_grupos.values():
            for item in items:
                rutas_permitidas.append(item["ruta"])

        request.state.menu_grupos = menu_grupos
        request.state.rutas_permitidas = rutas_permitidas

        # 4. Verificar si la ruta solicitada está autorizada para esta Oficina + Rol
        if path in BASE_AUTH_PATHS:
            return await call_next(request)

        autorizado = False
        for ruta in rutas_permitidas:
            ruta_limpia = ruta.rstrip("/")
            if not ruta_limpia:
                continue
            if path == ruta_limpia or path.startswith(ruta_limpia + "/"):
                autorizado = True
                break

        if not autorizado:
            return RedirectResponse("/acceso-denegado", status_code=302)

        return await call_next(request)
