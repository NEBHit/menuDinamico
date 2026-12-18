import hashlib
import secrets
import string
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List, Optional, Union
from sqlmodel import Session

from config.settings import settings
from models.usuario_model import UsuarioModel
from repositories import usuario_repo, usuarioMenu_repo


class UsuarioService:
    def __init__(self, session: Session):
        self.session = session

    @staticmethod
    def hash_password(password: str) -> str:
        """Genera hash SHA-256 forzando la contraseña a MAYÚSCULAS y sin espacios."""
        return hashlib.sha256(password.strip().upper().encode("utf-8")).hexdigest()

    def authenticate(self, usuario: str, clave: str) -> Union[UsuarioModel, str, bool, None]:
        user = usuario_repo.get_by_usuarioName(self.session, usuario.strip().upper())
        if not user:
            return None

        if not user.activo:
            return "NO ACTIVO"

        if user.oficina and not user.oficina.activo:
            return "OFICINA INACTIVA"

        clave_ingresada = clave.strip()
        clave_upper = clave_ingresada.upper()

        hash_ingresado = hashlib.sha256(clave_ingresada.encode("utf-8")).hexdigest()
        hash_upper = hashlib.sha256(clave_upper.encode("utf-8")).hexdigest()
        clave_en_bd = (user.clave or "").strip()

        if (
            clave_en_bd == clave_ingresada
            or clave_en_bd == clave_upper
            or clave_en_bd.lower() == hash_ingresado.lower()
            or clave_en_bd.lower() == hash_upper.lower()
        ):
            return user

        return False

    def actualizar_fechaUltimoLogin(self, usuario: UsuarioModel) -> UsuarioModel:
        usuario.fechaUltimoLogin = datetime.now()
        return usuario_repo.update(self.session, usuario)

    def actualizar_clave(self, usuario: UsuarioModel) -> Optional[UsuarioModel]:
        user_db = usuario_repo.get_by_idUsuario(self.session, usuario.idUsuario)
        if not user_db:
            return None
        user_db.clave = usuario.clave
        return usuario_repo.update(self.session, user_db)

    def restablecer_clave_y_enviar_mail(self, nombre_usuario: str, email_destino: str) -> Optional[bool]:
        user = usuario_repo.get_by_usuarioName(self.session, nombre_usuario.strip().upper())
        if not user or not user.activo:
            return None

        caracteres = string.ascii_uppercase + string.digits
        clave_temporal = "".join(secrets.choice(caracteres) for _ in range(8))

        envio_ok = self.enviar_email_clave_temporal(email_destino, user.usuario, clave_temporal)
        if not envio_ok:
            return False

        user.clave = self.hash_password(clave_temporal)
        self.actualizar_clave(user)
        return True

    @staticmethod
    def enviar_email_clave_temporal(destinatario: str, nombre_usuario: str, clave_temporal: str) -> bool:
        remitente = getattr(settings, "MAIL_FROM", None) or "sistemas@9dejulio.gov.ar"

        mensaje = MIMEMultipart("alternative")
        mensaje["Subject"] = f"Recuperación de Acceso - {settings.APP_TITLE}"
        mensaje["From"] = remitente
        mensaje["To"] = destinatario

        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; color: #1e293b; background-color: #f8fafc; padding: 20px;">
            <div style="max-width: 500px; margin: auto; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 25px;">
                <h3 style="color: #00897b; margin-top: 0;">Restablecimiento de Credenciales</h3>
                <p>Se ha generado una nueva contraseña provisoria para su acceso al sistema:</p>
                <div style="background-color: #f1f5f9; border-left: 4px solid #00897b; padding: 12px 16px; margin: 20px 0;">
                    <p style="margin: 0 0 8px 0;"><strong>Usuario:</strong> {nombre_usuario}</p>
                    <p style="margin: 0;"><strong>Contraseña provisoria:</strong> <code>{clave_temporal}</code></p>
                </div>
                <p style="font-size: 0.85rem; color: #64748b;">
                    Inicie sesión con esta clave y cámbiela a la brevedad desde la opción "Cambiar contraseña".
                </p>
            </div>
        </body>
        </html>
        """
        cuerpo_plano = (
            f"Se ha generado una nueva contraseña provisoria.\n\n"
            f"Usuario: {nombre_usuario}\n"
            f"Contraseña provisoria: {clave_temporal}\n\n"
            f"Municipalidad de 9 de Julio"
        )

        mensaje.attach(MIMEText(cuerpo_plano, "plain"))
        mensaje.attach(MIMEText(html_body, "html"))

        try:
            with smtplib.SMTP(settings.MAIL_SERVER, settings.MAIL_PORT, timeout=15) as server:
                server.send_message(mensaje)
            return True
        except Exception as e:
            print(f"[SMTP Relay Error] Falló el despacho de correo: {e}")
            return False

    # ==========================
    # OPERACIONES CRUD
    # ==========================
    def listar_usuarios(self) -> List[UsuarioModel]:
        return usuario_repo.get_all(self.session)

    def listar_usuarios_por_oficina(self, id_oficina: int, solo_activos: bool = False) -> List[UsuarioModel]:
        return usuario_repo.get_by_oficina(self.session, id_oficina, solo_activos=solo_activos)

    def contar_permisos_por_usuario(self) -> dict:
        return usuarioMenu_repo.count_permisos_por_usuario_map(self.session)

    def obtener_por_id(self, id_usuario: int) -> Optional[UsuarioModel]:
        return usuario_repo.get_by_idUsuario(self.session, id_usuario)

    def obtener_por_nombre_usuario(self, usuario: str) -> Optional[UsuarioModel]:
        return usuario_repo.get_by_usuarioName(self.session, usuario)

    def crear_usuario(
        self,
        usuario: str,
        clave: str,
        id_oficina: int,
        apellido: Optional[str] = None,
        nombre: Optional[str] = None,
        email: Optional[str] = None,
    ) -> Optional[UsuarioModel]:
        usuario_norm = usuario.strip().upper()
        if usuario_repo.get_by_usuarioName(self.session, usuario_norm):
            return None
        nuevo = UsuarioModel(
            usuario=usuario_norm,
            clave=self.hash_password(clave),
            apellido=apellido.strip().upper() if apellido and apellido.strip() else None,
            nombre=nombre.strip().upper() if nombre and nombre.strip() else None,
            email=email.strip().lower() if email and email.strip() else None,
            idOficina=id_oficina,
            activo=True,
        )
        return usuario_repo.create(self.session, nuevo)

    def actualizar_usuario(
        self,
        id_usuario: int,
        usuario: str,
        id_oficina: int,
        apellido: Optional[str] = None,
        nombre: Optional[str] = None,
        email: Optional[str] = None,
        clave: Optional[str] = None,
        activo: bool = True,
    ) -> Optional[UsuarioModel]:
        user = usuario_repo.get_by_idUsuario(self.session, id_usuario)
        if not user:
            return None
        cambio_oficina = user.idOficina != id_oficina
        user.usuario = usuario.strip().upper()
        user.idOficina = id_oficina
        user.apellido = apellido.strip().upper() if apellido and apellido.strip() else None
        user.nombre = nombre.strip().upper() if nombre and nombre.strip() else None
        user.email = email.strip().lower() if email and email.strip() else None
        user.activo = activo
        if clave and clave.strip():
            user.clave = self.hash_password(clave)
        actualizado = usuario_repo.update(self.session, user)
        if cambio_oficina:
            usuarioMenu_repo.limpiar_permisos_fuera_de_oficina(self.session, id_usuario, id_oficina)
        return actualizado

    def eliminar_usuario(self, id_usuario: int) -> str:
        user = usuario_repo.get_by_idUsuario(self.session, id_usuario)
        if not user:
            return "no existe"
        if user.usuario.upper() == "ADMIN":
            return "protegido"
        usuario_repo.delete(self.session, user)
        return "exito"
