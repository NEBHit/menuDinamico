from fastapi import Request
from fastapi.responses import JSONResponse, RedirectResponse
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

WRITE_METHODS = ("POST", "PUT", "PATCH", "DELETE")


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # 1. Rutas públicas
        if path.startswith(PUBLIC_PATHS):
            request.state.menu_items = []
            request.state.rutas_permitidas = []
            request.state.solo_lectura = False
            request.state.rol_actual = None
            return await call_next(request)

        # 2. Requiere sesión iniciada con Usuario y Oficina
        user = request.session.get("user")
        user_id = request.session.get("user_id")
        id_oficina = request.session.get("id_oficina")

        if not user or not user_id or not id_oficina:
            request.session.clear()
            return RedirectResponse("/login", status_code=302)

        # 3. Cargar menú dinámico y roles por pantalla desde UsuarioMenu ∩ OficinaMenu
        with Session(engine) as session:
            menu_service = MenuService(session)
            menu_items = menu_service.listar_menus_usuario_dict(int(user_id), int(id_oficina))

        rutas_permitidas = [item["ruta"] for item in menu_items]

        request.state.menu_items = menu_items
        request.state.rutas_permitidas = rutas_permitidas
        request.state.solo_lectura = False
        request.state.rol_actual = None

        # 4. Rutas base autenticadas
        if path in BASE_AUTH_PATHS:
            return await call_next(request)

        # 5. Verificar si la ruta solicitada está autorizada para este Usuario (coincidencia más específica)
        menu_coincidente = None
        mejor_largo = -1
        for item in menu_items:
            ruta_limpia = (item["ruta"] or "").rstrip("/")
            if not ruta_limpia:
                continue
            if path == ruta_limpia or path.startswith(ruta_limpia + "/"):
                if len(ruta_limpia) > mejor_largo:
                    mejor_largo = len(ruta_limpia)
                    menu_coincidente = item

        if not menu_coincidente:
            if request.method.upper() in ("DELETE", "PUT", "PATCH") or "application/json" in request.headers.get("accept", ""):
                return JSONResponse(status_code=403, content={"error": "No tiene permisos para acceder a este recurso."})
            return RedirectResponse("/acceso-denegado", status_code=302)

        request.state.solo_lectura = bool(menu_coincidente["soloLectura"])
        request.state.rol_actual = menu_coincidente["rolNombre"]

        # 6. Bloquear operaciones de escritura cuando el rol sobre esta pantalla es Solo Lectura
        if request.state.solo_lectura and request.method.upper() in WRITE_METHODS:
            if request.method.upper() in ("DELETE", "PUT", "PATCH") or "application/json" in request.headers.get("accept", ""):
                return JSONResponse(
                    status_code=403,
                    content={"error": "Su rol en esta pantalla es Solo Lectura y no permite modificar datos."},
                )
            return RedirectResponse("/acceso-denegado", status_code=302)

        return await call_next(request)
