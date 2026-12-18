from typing import List, Optional
from sqlalchemy import func
from sqlmodel import Session, select
from models.rol_model import RolModel
from models.usuarioMenu_model import UsuarioMenuModel


def get_all(session: Session, solo_activos: bool = False) -> List[RolModel]:
    stmt = select(RolModel)
    if solo_activos:
        stmt = stmt.where(RolModel.activo == True)
    stmt = stmt.order_by(RolModel.idRol.asc())
    return session.exec(stmt).all()


def get_by_id(session: Session, id_rol: int) -> Optional[RolModel]:
    return session.get(RolModel, id_rol)


def get_by_nombre(session: Session, nombre: str) -> Optional[RolModel]:
    stmt = select(RolModel).where(func.upper(RolModel.nombre) == nombre.strip().upper())
    return session.exec(stmt).first()


def count_permisos_asociados(session: Session, id_rol: int) -> int:
    stmt = select(func.count(UsuarioMenuModel.idUsuario)).where(UsuarioMenuModel.idRol == id_rol)
    return session.exec(stmt).one()


def create(session: Session, rol: RolModel) -> RolModel:
    session.add(rol)
    session.commit()
    session.refresh(rol)
    return rol


def update(session: Session, rol: RolModel) -> RolModel:
    session.add(rol)
    session.commit()
    session.refresh(rol)
    return rol


def delete(session: Session, rol: RolModel) -> None:
    session.delete(rol)
    session.commit()
