import io
import random
import string
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Body, Depends, Form, Request, Response, status
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from sqlmodel import Session

from config.conexion import get_session
from config.settings import settings
from services.oficina_service import OficinaService
from services.rol_service import RolService
from services.usuario_service import UsuarioService

router = APIRouter()
templates = Jinja2Templates(directory="templates")


def generar_captcha(largo: int = 5):
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=largo))


def _contexto_login(request: Request, extra: dict = None) -> dict:
    ctx = {
        "request": request,
        "app_title": settings.APP_TITLE,
        "app_subtitle": settings.APP_SUBTITLE,
        "app_logo": "/static/imagenes/logo.jpg",
    }
    if extra:
        ctx.update(extra)
    return ctx


@router.get("/")
async def raiz(request: Request):
    return RedirectResponse("/inicio", status_code=302)


@router.get("/inicio")
async def inicio_view(request: Request):
    return templates.TemplateResponse(
        "inicio.html",
        {
            "request": request,
            "app_title": settings.APP_TITLE,
            "app_subtitle": settings.APP_SUBTITLE,
        },
    )


@router.get("/acceso-denegado")
async def acceso_denegado_view(request: Request):
    return templates.TemplateResponse(
        "acceso_denegado.html",
        {
            "request": request,
            "app_title": settings.APP_TITLE,
            "app_subtitle": settings.APP_SUBTITLE,
        },
        status_code=403,
    )


@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=302)


@router.get("/login")
async def login_get(request: Request):
    return templates.TemplateResponse("login.html", _contexto_login(request))


@router.post("/login")
async def login(
    request: Request,
    usuario: str = Form(...),
    clave: str = Form(...),
    captcha: str = Form(...),
    website: Optional[str] = Form(None),
    session: Session = Depends(get_session),
):
    # 1. Honeypot check
    if website:
        return templates.TemplateResponse(
            "login.html", _contexto_login(request, {"error_login": "Acceso inválido"})
        )

    # 2. Captcha check
    captcha_session = request.session.get("captcha")
    if not captcha_session:
        return templates.TemplateResponse(
            "login.html",
            _contexto_login(
                request,
                {"error_login": "Captcha expirado o no generado", "usuario": usuario},
            ),
        )

    if captcha.lower().strip() != captcha_session.lower().strip():
        return templates.TemplateResponse(
            "login.html",
            _contexto_login(
                request, {"error_login": "Captcha incorrecto", "usuario": usuario}
            ),
        )

    request.session.pop("captcha", None)

    # 3. Autenticación
    service = UsuarioService(session)
    auth_result = service.authenticate(usuario, clave)

    if auth_result is None:
        request.session["captcha"] = generar_captcha()
        return templates.TemplateResponse(
            "login.html",
            _contexto_login(
                request, {"error_login": "El usuario no existe", "usuario": usuario}
            ),
        )

    if auth_result == "NO ACTIVO":
        request.session["captcha"] = generar_captcha()
        return templates.TemplateResponse(
            "login.html",
            _contexto_login(
                request,
                {
                    "error_login": "Usuario no habilitado para usar la aplicación",
                    "usuario": usuario,
                },
            ),
        )

    if auth_result == "OFICINA INACTIVA":
        request.session["captcha"] = generar_captcha()
        return templates.TemplateResponse(
            "login.html",
            _contexto_login(
                request,
                {
                    "error_login": "La oficina asignada al usuario se encuentra inactiva",
                    "usuario": usuario,
                },
            ),
        )

    if auth_result is False:
        request.session["captcha"] = generar_captcha()
        return templates.TemplateResponse(
            "login.html",
            _contexto_login(
                request, {"error_login": "Contraseña incorrecta", "usuario": usuario}
            ),
        )

    # 4. Login exitoso: guardar Usuario, Oficina y Rol en sesión
    oficina_nombre = auth_result.oficina.nombre if auth_result.oficina else "SIN OFICINA"
    rol_nombre = auth_result.rol.nombre if auth_result.rol else "ADMIN"

    nombre_completo = " ".join(p for p in (auth_result.nombre, auth_result.apellido) if p)

    request.session.clear()
    request.session["user"] = auth_result.usuario
    request.session["user_id"] = auth_result.idUsuario
    request.session["apellido"] = auth_result.apellido or ""
    request.session["nombre"] = auth_result.nombre or ""
    request.session["nombre_apellido"] = nombre_completo or auth_result.usuario
    request.session["id_oficina"] = auth_result.idOficina
    request.session["oficina_nombre"] = oficina_nombre
    request.session["id_rol"] = auth_result.idRol
    request.session["rol_nombre"] = rol_nombre

    service.actualizar_fechaUltimoLogin(auth_result)

    return RedirectResponse("/inicio", status_code=302)


@router.post("/recuperar-clave")
async def recuperar_clave(
    request: Request,
    datos: dict = Body(...),
    session: Session = Depends(get_session),
):
    usuario_ingresado = datos.get("usuario", "").strip().upper()
    email_ingresado = datos.get("email", "").strip().lower()
    captcha_ingresado = datos.get("captcha", "").strip()

    captcha_session = request.session.get("captcha")
    if not captcha_session or captcha_ingresado.upper() != captcha_session.upper():
        request.session["captcha"] = generar_captcha()
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error": "Código de seguridad incorrecto"},
        )

    if not email_ingresado.endswith("@9dejulio.gov.ar"):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error": "Debe ingresar su correo oficial del Municipio (@9dejulio.gov.ar)"},
        )

    service = UsuarioService(session)
    exito = service.restablecer_clave_y_enviar_mail(usuario_ingresado, email_ingresado)

    if exito is None:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"error": "El usuario no existe o se encuentra inhabilitado"},
        )

    if exito is False:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"error": "No se pudo despachar el correo. Revise la configuración SMTP."},
        )

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"mensaje": f"Se envió una contraseña provisoria a {email_ingresado}. Revise su casilla e inicie sesión."},
    )


@router.get("/captcha")
async def captcha(request: Request):
    codigo = generar_captcha()
    request.session["captcha"] = codigo

    WIDTH = 320
    HEIGHT = 110
    img = Image.new("RGB", (WIDTH, HEIGHT), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    try:
        font = ImageFont.truetype("arialbd.ttf", 58)
    except Exception:
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", 58)
        except Exception:
            font = ImageFont.load_default()

    for _ in range(1000):
        draw.point(
            (random.randint(0, WIDTH), random.randint(0, HEIGHT)),
            fill=(random.randint(180, 255), random.randint(180, 255), random.randint(180, 255)),
        )

    for _ in range(8):
        draw.line(
            (random.randint(0, WIDTH), random.randint(0, HEIGHT), random.randint(0, WIDTH), random.randint(0, HEIGHT)),
            fill=(random.randint(120, 180), random.randint(120, 180), random.randint(120, 180)),
            width=random.randint(1, 3),
        )

    espacio = 15
    ancho_total = sum((font.getbbox(letra)[2] - font.getbbox(letra)[0]) + espacio for letra in codigo) - espacio
    x = (WIDTH - ancho_total) // 2

    for letra in codigo:
        bbox = font.getbbox(letra)
        ancho_letra = bbox[2] - bbox[0]
        angulo = random.randint(-5, 5)

        char_img = Image.new("RGBA", (70, 70), (255, 255, 255, 0))
        char_draw = ImageDraw.Draw(char_img)
        char_draw.text((10, 5), letra, font=font, fill=(0, 0, 0))

        char_img = char_img.rotate(angulo, expand=True, resample=Image.BICUBIC)
        y = random.randint(8, 22)
        img.paste(char_img, (x, y), char_img)
        x += ancho_letra + espacio

    warped = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    buffer = io.BytesIO()
    warped.save(buffer, format="PNG", optimize=True)
    buffer.seek(0)

    headers = {
        "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
        "Pragma": "no-cache",
        "Expires": "0",
    }
    return Response(content=buffer.read(), media_type="image/png", headers=headers)


@router.put("/cambiar-clave")
async def update_clave(
    request: Request,
    usuario_data: dict = Body(...),
    session: Session = Depends(get_session),
):
    captcha_session = request.session.get("captcha")
    captcha_cambio = usuario_data.get("captcha_cambio", "").strip()

    if not captcha_session or captcha_cambio.upper() != captcha_session.upper():
        request.session["captcha"] = generar_captcha()
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error": "Código de seguridad incorrecto"},
        )

    request.session.pop("captcha", None)

    nombre_usuario = usuario_data.get("usuarioMod", "").strip().upper()
    clave_actual = usuario_data.get("clave_actual", "").strip().upper()
    clave_nueva = usuario_data.get("clave_nueva", "").strip().upper()
    clave_repetir = usuario_data.get("clave_repetir", "").strip().upper()

    if not clave_nueva or clave_nueva != clave_repetir:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error": "Las nuevas contraseñas no coinciden o están vacías"},
        )

    service = UsuarioService(session)
    user_db = service.authenticate(nombre_usuario, clave_actual)

    if user_db is None:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"error": "Usuario no registrado"},
        )

    if user_db in ("NO ACTIVO", "OFICINA INACTIVA"):
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"error": "Usuario u oficina inhabilitados"},
        )

    if user_db is False:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error": "La contraseña actual es incorrecta"},
        )

    user_db.clave = service.hash_password(clave_nueva)
    usuario_guardado = service.actualizar_clave(user_db)

    if not usuario_guardado:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"error": "No se pudo actualizar la contraseña"},
        )

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"mensaje": "Contraseña actualizada exitosamente"},
    )


# =========================================================================
# ABM DE USUARIOS (SOLO OFICINAS CON PERMISO /usuarios)
# =========================================================================
@router.get("/usuarios")
async def listar_usuarios_view(
    request: Request,
    error: Optional[str] = None,
    session: Session = Depends(get_session),
):
    usr_service = UsuarioService(session)
    ofi_service = OficinaService(session)
    rol_service = RolService(session)

    usuarios = usr_service.listar_usuarios()
    oficinas = ofi_service.listar_oficinas(solo_activas=True)
    roles = rol_service.listar_roles(solo_activos=True)

    return templates.TemplateResponse(
        "tabla_usuario.html",
        {
            "request": request,
            "usuarios": usuarios,
            "oficinas": oficinas,
            "roles": roles,
            "error_msg": error,
        },
    )


@router.post("/usuarios/agregar")
async def agregar_usuario_post(
    usuario: str = Form(...),
    clave: str = Form(...),
    idOficina: int = Form(...),
    idRol: int = Form(1),
    apellido: Optional[str] = Form(None),
    nombre: Optional[str] = Form(None),
    email: Optional[str] = Form(None),
    session: Session = Depends(get_session),
):
    service = UsuarioService(session)
    creado = service.crear_usuario(
        usuario=usuario,
        clave=clave,
        id_oficina=idOficina,
        id_rol=idRol,
        apellido=apellido,
        nombre=nombre,
        email=email,
    )
    if not creado:
        return RedirectResponse("/usuarios?error=Ya+existe+un+usuario+con+ese+nombre", status_code=303)
    return RedirectResponse("/usuarios", status_code=303)


@router.post("/usuarios/editar")
async def editar_usuario_post(
    idUsuario: int = Form(...),
    usuario: str = Form(...),
    idOficina: int = Form(...),
    idRol: int = Form(1),
    apellido: Optional[str] = Form(None),
    nombre: Optional[str] = Form(None),
    email: Optional[str] = Form(None),
    clave: Optional[str] = Form(None),
    activo: Optional[str] = Form("1"),
    session: Session = Depends(get_session),
):
    service = UsuarioService(session)
    es_activo = activo in ("1", "on", "true", "True")
    service.actualizar_usuario(
        id_usuario=idUsuario,
        usuario=usuario,
        id_oficina=idOficina,
        id_rol=idRol,
        apellido=apellido,
        nombre=nombre,
        email=email,
        clave=clave,
        activo=es_activo,
    )
    return RedirectResponse("/usuarios", status_code=303)


@router.delete("/usuarios/{idUsuario}")
async def eliminar_usuario_delete(
    idUsuario: int,
    session: Session = Depends(get_session),
):
    service = UsuarioService(session)
    res = service.eliminar_usuario(idUsuario)
    if res == "no existe":
        return JSONResponse(status_code=404, content={"error": "Usuario no encontrado."})
    if res == "protegido":
        return JSONResponse(
            status_code=409,
            content={"error": "No se puede eliminar el usuario administrador principal (ADMIN)."},
        )
    return JSONResponse(status_code=200, content={"message": "Usuario eliminado exitosamente."})
