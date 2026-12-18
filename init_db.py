import hashlib
import os
from urllib.parse import quote_plus
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlmodel import SQLModel, Session, select

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

# 1. Asegurar que exista la base de datos antes de crear las tablas
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = quote_plus(os.getenv("DB_PASSWORD", ""))
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "menuDinamico")

server_url = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/?charset=utf8mb4"
server_engine = create_engine(server_url)
with server_engine.begin() as conn:
    conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
server_engine.dispose()

from config.conexion import engine
import models
from models.oficina_model import OficinaModel
from models.rol_model import RolModel
from models.menu_model import MenuModel
from models.oficinaMenu_model import OficinaMenuModel
from models.usuario_model import UsuarioModel
from models.usuarioMenu_model import UsuarioMenuModel


def hash_pass(p: str) -> str:
    return hashlib.sha256(p.strip().upper().encode("utf-8")).hexdigest()


def inicializar():
    print(f"Creando tablas en la base de datos {DB_NAME}...")
    SQLModel.metadata.create_all(engine)
    print("Tablas creadas exitosamente.")

    with Session(engine) as session:
        # 1. Oficina inicial: SISTEMAS
        oficina_sistemas = session.exec(
            select(OficinaModel).where(OficinaModel.nombre == "SISTEMAS")
        ).first()
        if not oficina_sistemas:
            oficina_sistemas = OficinaModel(
                nombre="SISTEMAS",
                descripcion="OFICINA ADMINISTRADORA DEL SISTEMA Y PERMISOS",
                color="#be1574",
                activo=True,
            )
            session.add(oficina_sistemas)
            session.commit()
            session.refresh(oficina_sistemas)
            print("Oficina SISTEMAS creada.")

        # 2. Roles iniciales: ADMIN (ABM) y SOLO LECTURA
        rol_admin = session.exec(
            select(RolModel).where(RolModel.nombre == "ADMIN")
        ).first()
        if not rol_admin:
            rol_admin = RolModel(
                nombre="ADMIN",
                descripcion="ACCESO COMPLETO (ABM: ALTA, BAJA Y MODIFICACIÓN)",
                soloLectura=False,
                activo=True,
            )
            session.add(rol_admin)
            session.commit()
            session.refresh(rol_admin)
            print("Rol ADMIN creado.")

        rol_lectura = session.exec(
            select(RolModel).where(RolModel.nombre == "SOLO LECTURA")
        ).first()
        if not rol_lectura:
            rol_lectura = RolModel(
                nombre="SOLO LECTURA",
                descripcion="ÚNICAMENTE VISUALIZACIÓN Y CONSULTA DE DATOS",
                soloLectura=True,
                activo=True,
            )
            session.add(rol_lectura)
            session.commit()
            session.refresh(rol_lectura)
            print("Rol SOLO LECTURA creado.")

        # 3. Usuario inicial único: ADMIN (en oficina SISTEMAS)
        admin_user = session.exec(
            select(UsuarioModel).where(UsuarioModel.usuario == "ADMIN")
        ).first()
        if not admin_user:
            admin_user = UsuarioModel(
                usuario="ADMIN",
                clave=hash_pass("Verde14582!"),
                apellido="SISTEMAS",
                nombre="ADMINISTRADOR",
                email="sistemas@9dejulio.gov.ar",
                idOficina=oficina_sistemas.idOficina,
                activo=True,
            )
            session.add(admin_user)
            session.commit()
            session.refresh(admin_user)
            print("Usuario ADMIN creado en oficina SISTEMAS (clave: Verde14582!).")

        # 4. Opciones de menú administrativas iniciales
        menus_base = [
            ("OFICINAS", "/oficinas", "fa-solid fa-building-columns", 1),
            ("ROLES", "/roles", "fa-solid fa-user-shield", 2),
            ("USUARIOS", "/usuarios", "fa-solid fa-users", 3),
            ("OPCIONES DE MENÚ", "/menus", "fa-solid fa-bars", 4),
            ("PERMISOS POR USUARIO", "/permisos-menu", "fa-solid fa-sliders", 5),
        ]

        menus_creados = []
        for titulo, ruta, icono, orden in menus_base:
            m = session.exec(select(MenuModel).where(MenuModel.ruta == ruta)).first()
            if not m:
                m = MenuModel(
                    titulo=titulo,
                    ruta=ruta,
                    icono=icono,
                    orden=orden,
                    activo=True,
                )
                session.add(m)
                session.commit()
                session.refresh(m)
            menus_creados.append(m)

        # 5. Asignar menús administrativos a la oficina SISTEMAS (OficinaMenu)
        #    y habilitarlos para el usuario ADMIN con rol ADMIN (UsuarioMenu)
        for m in menus_creados:
            existe_om = session.get(OficinaMenuModel, (oficina_sistemas.idOficina, m.idMenu))
            if not existe_om:
                session.add(
                    OficinaMenuModel(
                        idOficina=oficina_sistemas.idOficina,
                        idMenu=m.idMenu,
                    )
                )
            existe_um = session.get(UsuarioMenuModel, (admin_user.idUsuario, m.idMenu))
            if not existe_um:
                session.add(
                    UsuarioMenuModel(
                        idUsuario=admin_user.idUsuario,
                        idMenu=m.idMenu,
                        idRol=rol_admin.idRol,
                    )
                )
        session.commit()
        print("Permisos iniciales asignados a SISTEMAS y usuario ADMIN.")
        print("¡Inicialización completada con éxito!")


if __name__ == "__main__":
    inicializar()
