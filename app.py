import logging

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from sqlmodel import Session
from starlette.middleware.sessions import SessionMiddleware

from config.auth import AuthMiddleware
from config.conexion import get_session
from config.security import limiter
from config.settings import settings

from routers.usuario_router import router as usuario_router
from routers.oficina_router import router as oficina_router
from routers.rol_router import router as rol_router
from routers.menu_router import router as menu_router
from services.menu_service import MenuService

# Registrar modelos SQLModel
import models

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
)

app = FastAPI(
    title=f"{settings.APP_TITLE} - {settings.APP_SUBTITLE}",
    description="Sistema base con autenticación y menú dinámico por Oficina y Rol",
    debug=True,
)

# Configuración global accesible en templates vía request.app.state.settings
app.state.settings = settings

# Rate Limiter
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc):
    return JSONResponse(
        status_code=429,
        content={"detail": "Demasiados intentos. Intente más tarde."},
    )


# Middlewares (AuthMiddleware se ejecuta después de SessionMiddleware)
app.add_middleware(AuthMiddleware)

SESSION_SECRET_KEY = settings.SECRET_KEY
if not SESSION_SECRET_KEY:
    raise RuntimeError("No se encontró la variable SECRET_KEY")

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    same_site="lax",
)

# Archivos estáticos y templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Routers del núcleo
app.include_router(usuario_router, prefix="", tags=["usuario"])
app.include_router(oficina_router, prefix="", tags=["oficina"])
app.include_router(rol_router, prefix="", tags=["rol"])
app.include_router(menu_router, prefix="", tags=["menu"])


# Ruta dinámica genérica para nuevos ítems de menú aún sin módulo implementado
@app.get("/{ruta_dinamica:path}")
async def vista_modulo_dinamico(
    ruta_dinamica: str,
    request: Request,
    session: Session = Depends(get_session),
):
    ruta_completa = "/" + ruta_dinamica.strip("/")
    menu_service = MenuService(session)
    menu_obj = menu_service.obtener_por_ruta(ruta_completa)

    if menu_obj:
        return templates.TemplateResponse(
            "modulo_pendiente.html",
            {
                "request": request,
                "menu_titulo": menu_obj.titulo,
                "menu_ruta": menu_obj.ruta,
                "menu_icono": menu_obj.icono,
            },
        )

    return JSONResponse(status_code=404, content={"detail": "Ruta no encontrada"})
