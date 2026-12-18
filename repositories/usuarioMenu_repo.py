from typing import Dict, List, Tuple
from sqlalchemy import func
from sqlmodel import Session, select

from models.menu_model import MenuModel
from models.oficinaMenu_model import OficinaMenuModel
from models.rol_model import RolModel
from models.usuarioMenu_model import UsuarioMenuModel
from models.usuario_model import UsuarioModel


def get_permisos_de_usuario(session: Session, id_usuario: int, id_oficina: int) -> List[Tuple[MenuModel, RolModel]]:
    """
    Devuelve las tuplas (MenuModel, RolModel) habilitadas para el usuario,
    asegurando que el menú pertenezca también a la oficina actual del usuario
    y que tanto el menú como el rol estén activos.
    """
    stmt = (
        select(MenuModel, RolModel)
        .join(UsuarioMenuModel, UsuarioMenuModel.idMenu == MenuModel.idMenu)
        .join(RolModel, RolModel.idRol == UsuarioMenuModel.idRol)
        .join(
            OficinaMenuModel,
            (OficinaMenuModel.idMenu == MenuModel.idMenu)
            & (OficinaMenuModel.idOficina == id_oficina),
        )
        .where(
            (UsuarioMenuModel.idUsuario == id_usuario)
            & (MenuModel.activo == True)
            & (RolModel.activo == True)
        )
        .order_by(MenuModel.orden.asc(), MenuModel.idMenu.asc())
    )
    return list(session.exec(stmt).all())


def get_mapa_roles_por_usuario(session: Session, id_usuario: int) -> Dict[int, int]:
    stmt = select(UsuarioMenuModel.idMenu, UsuarioMenuModel.idRol).where(
        UsuarioMenuModel.idUsuario == id_usuario
    )
    return {id_menu: id_rol for id_menu, id_rol in session.exec(stmt).all()}


def count_permisos_por_usuario_map(session: Session) -> Dict[int, int]:
    """Cuenta cuántos menús habilitados (válidos para su oficina) tiene cada usuario."""
    stmt = (
        select(UsuarioMenuModel.idUsuario, func.count(UsuarioMenuModel.idMenu))
        .join(UsuarioModel, UsuarioModel.idUsuario == UsuarioMenuModel.idUsuario)
        .join(
            OficinaMenuModel,
            (OficinaMenuModel.idOficina == UsuarioModel.idOficina)
            & (OficinaMenuModel.idMenu == UsuarioMenuModel.idMenu),
        )
        .group_by(UsuarioMenuModel.idUsuario)
    )
    return {uid: cnt for uid, cnt in session.exec(stmt).all()}


def reemplazar_permisos_usuario(session: Session, id_usuario: int, permisos: Dict[int, int]) -> None:
    """
    Reemplaza todos los permisos de menú de un usuario.
    `permisos` es un dict {idMenu: idRol}. Los menús no incluidos quedan como "No ver".
    """
    existentes = session.exec(
        select(UsuarioMenuModel).where(UsuarioMenuModel.idUsuario == id_usuario)
    ).all()
    for rel in existentes:
        session.delete(rel)
    session.flush()

    for id_menu, id_rol in permisos.items():
        if id_menu and id_rol:
            session.add(
                UsuarioMenuModel(
                    idUsuario=id_usuario,
                    idMenu=int(id_menu),
                    idRol=int(id_rol),
                )
            )
    session.commit()


def limpiar_permisos_fuera_de_oficina(session: Session, id_usuario: int, id_oficina: int) -> None:
    """Elimina permisos de UsuarioMenu que no pertenecen a la oficina indicada."""
    ids_validos = set(
        session.exec(
            select(OficinaMenuModel.idMenu).where(OficinaMenuModel.idOficina == id_oficina)
        ).all()
    )
    existentes = session.exec(
        select(UsuarioMenuModel).where(UsuarioMenuModel.idUsuario == id_usuario)
    ).all()
    cambio = False
    for rel in existentes:
        if rel.idMenu not in ids_validos:
            session.delete(rel)
            cambio = True
    if cambio:
        session.commit()


def count_permisos_por_rol(session: Session, id_rol: int) -> int:
    stmt = select(func.count(UsuarioMenuModel.idUsuario)).where(UsuarioMenuModel.idRol == id_rol)
    return session.exec(stmt).one()
