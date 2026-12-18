from typing import List, Optional
from sqlalchemy import func
from sqlmodel import Session, select
from models.oficina_model import OficinaModel
from models.usuario_model import UsuarioModel


def get_all(session: Session, solo_activas: bool = False) -> List[OficinaModel]:
    stmt = select(OficinaModel)
    if solo_activas:
        stmt = stmt.where(OficinaModel.activo == True)
    stmt = stmt.order_by(OficinaModel.nombre.asc())
    return session.exec(stmt).all()


def get_by_id(session: Session, id_oficina: int) -> Optional[OficinaModel]:
    return session.get(OficinaModel, id_oficina)


def get_by_nombre(session: Session, nombre: str) -> Optional[OficinaModel]:
    stmt = select(OficinaModel).where(func.upper(OficinaModel.nombre) == nombre.strip().upper())
    return session.exec(stmt).first()


def count_usuarios_asociados(session: Session, id_oficina: int) -> int:
    stmt = select(func.count(UsuarioModel.idUsuario)).where(UsuarioModel.idOficina == id_oficina)
    return session.exec(stmt).one()


def create(session: Session, oficina: OficinaModel) -> OficinaModel:
    session.add(oficina)
    session.commit()
    session.refresh(oficina)
    return oficina


def update(session: Session, oficina: OficinaModel) -> OficinaModel:
    session.add(oficina)
    session.commit()
    session.refresh(oficina)
    return oficina


def delete(session: Session, oficina: OficinaModel) -> None:
    session.delete(oficina)
    session.commit()
