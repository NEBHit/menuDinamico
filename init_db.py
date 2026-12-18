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
                activo=True,
            )
            session.add(oficina_sistemas)
            session.commit()
            session.refresh(oficina_sistemas)
            print("Oficina SISTEMAS creada.")

        # 2. Rol inicial: ADMIN (por defecto nunca NULL)
        rol_admin = session.exec(
            select(RolModel).where(RolModel.nombre == "ADMIN")
        ).first()
        if not rol_admin:
            rol_admin = RolModel(
                nombre="ADMIN",
                descripcion="ROL PRINCIPAL ADMINISTRADOR",
                activo=True,
            )
            session.add(rol_admin)
            session.commit()
            session.refresh(rol_admin)
            print("Rol ADMIN creado.")

        # 3. Usuario inicial único: ADMIN (en oficina SISTEMAS con rol ADMIN)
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
                idRol=rol_admin.idRol,
                activo=True,
            )
            session.add(admin_user)
            session.commit()
            print("Usuario ADMIN creado en oficina SISTEMAS (clave: Verde14582!).")

        # 4. Opciones de menú administrativas iniciales
        menus_base = [
            ("OFICINAS", "/oficinas", "fa-solid fa-building-columns", "ADMINISTRACIÓN", 1),
            ("ROLES", "/roles", "fa-solid fa-user-shield", "ADMINISTRACIÓN", 2),
            ("USUARIOS", "/usuarios", "fa-solid fa-users", "ADMINISTRACIÓN", 3),
            ("OPCIONES DE MENÚ", "/menus", "fa-solid fa-bars", "ADMINISTRACIÓN", 4),
            ("PERMISOS POR OFICINA", "/permisos-menu", "fa-solid fa-sliders", "ADMINISTRACIÓN", 5),
        ]

        menus_creados = []
        for titulo, ruta, icono, grupo, orden in menus_base:
            m = session.exec(select(MenuModel).where(MenuModel.ruta == ruta)).first()
            if not m:
                m = MenuModel(
                    titulo=titulo,
                    ruta=ruta,
                    icono=icono,
                    grupo=grupo,
                    orden=orden,
                    activo=True,
                )
                session.add(m)
                session.commit()
                session.refresh(m)
            menus_creados.append(m)

        # 5. Asignar menús administrativos a la terna (SISTEMAS, ADMIN, idMenu)
        for m in menus_creados:
            existe = session.get(
                OficinaMenuModel,
                (oficina_sistemas.idOficina, rol_admin.idRol, m.idMenu),
            )
            if not existe:
                session.add(
                    OficinaMenuModel(
                        idOficina=oficina_sistemas.idOficina,
                        idRol=rol_admin.idRol,
                        idMenu=m.idMenu,
                    )
                )
        session.commit()
        print("Permisos iniciales asignados a (SISTEMAS, ADMIN).")
        print("¡Inicialización completada con éxito!")


if __name__ == "__main__":
    inicializar()
