from typing import Dict, List
from sqlmodel import Session, select

from models.menu_model import MenuModel
from models.oficinaMenu_model import OficinaMenuModel
from models.oficina_model import OficinaModel
from models.usuarioMenu_model import UsuarioMenuModel
from models.usuario_model import UsuarioModel


def get_ids_oficina_por_menu(session: Session, id_menu: int) -> List[int]:
    stmt = select(OficinaMenuModel.idOficina).where(OficinaMenuModel.idMenu == id_menu)
    return list(session.exec(stmt).all())


def get_mapa_oficinas_por_menu(session: Session) -> Dict[int, List[OficinaModel]]:
    stmt = (
        select(OficinaMenuModel.idMenu, OficinaModel)
        .join(OficinaModel, OficinaModel.idOficina == OficinaMenuModel.idOficina)
        .order_by(OficinaModel.nombre.asc())
    )
    mapa: Dict[int, List[OficinaModel]] = {}
    for id_menu, oficina in session.exec(stmt).all():
        mapa.setdefault(id_menu, []).append(oficina)
    return mapa


def get_menus_por_oficina(session: Session, id_oficina: int, solo_activos: bool = True) -> List[MenuModel]:
    stmt = (
        select(MenuModel)
        .join(OficinaMenuModel, OficinaMenuModel.idMenu == MenuModel.idMenu)
        .where(OficinaMenuModel.idOficina == id_oficina)
    )
    if solo_activos:
        stmt = stmt.where(MenuModel.activo == True)
    stmt = stmt.order_by(MenuModel.orden.asc(), MenuModel.idMenu.asc())
    return list(session.exec(stmt).all())


def reemplazar_oficinas_de_menu(session: Session, id_menu: int, ids_oficina: List[int]) -> None:
    """
    Asigna el conjunto de oficinas que tienen disponible un menú.
    Si una oficina deja de tener este menú, limpia también los permisos de UsuarioMenu
    de los usuarios de esa oficina sobre este menú.
    """
    nuevos_ids = set(int(x) for x in ids_oficina)
    existentes = session.exec(
        select(OficinaMenuModel).where(OficinaMenuModel.idMenu == id_menu)
    ).all()
    anteriores_ids = {rel.idOficina for rel in existentes}

    for rel in existentes:
        if rel.idOficina not in nuevos_ids:
            session.delete(rel)
    session.flush()

    for id_ofi in nuevos_ids - anteriores_ids:
        session.add(OficinaMenuModel(idOficina=id_ofi, idMenu=id_menu))

    oficinas_quitadas = anteriores_ids - nuevos_ids
    if oficinas_quitadas:
        usuarios_afectados = session.exec(
            select(UsuarioModel.idUsuario).where(UsuarioModel.idOficina.in_(oficinas_quitadas))
        ).all()
        if usuarios_afectados:
            permisos_obsoletos = session.exec(
                select(UsuarioMenuModel).where(
                    (UsuarioMenuModel.idMenu == id_menu)
                    & (UsuarioMenuModel.idUsuario.in_(usuarios_afectados))
                )
            ).all()
            for p in permisos_obsoletos:
                session.delete(p)

    session.commit()
