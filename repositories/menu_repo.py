from typing import List, Optional
from sqlalchemy import func
from sqlmodel import Session, select
from models.menu_model import MenuModel


def get_all(session: Session, solo_activos: bool = False) -> List[MenuModel]:
    stmt = select(MenuModel)
    if solo_activos:
        stmt = stmt.where(MenuModel.activo == True)
    stmt = stmt.order_by(MenuModel.orden.asc(), MenuModel.idMenu.asc())
    return session.exec(stmt).all()


def get_by_id(session: Session, id_menu: int) -> Optional[MenuModel]:
    return session.get(MenuModel, id_menu)


def get_by_ruta(session: Session, ruta: str) -> Optional[MenuModel]:
    stmt = select(MenuModel).where(MenuModel.ruta == ruta.strip())
    return session.exec(stmt).first()


def get_proximo_orden(session: Session) -> int:
    max_ord = session.exec(select(func.max(MenuModel.orden))).one()
    return (max_ord or 0) + 1


def create(session: Session, menu: MenuModel) -> MenuModel:
    session.add(menu)
    session.commit()
    session.refresh(menu)
    return menu


def update(session: Session, menu: MenuModel) -> MenuModel:
    session.add(menu)
    session.commit()
    session.refresh(menu)
    return menu


def delete(session: Session, menu: MenuModel) -> None:
    session.delete(menu)
    session.commit()
