from typing import List, Optional
from sqlmodel import Session, select
from models.usuario_model import UsuarioModel


def get_all(session: Session) -> List[UsuarioModel]:
    stmt = select(UsuarioModel).order_by(UsuarioModel.usuario.asc())
    return session.exec(stmt).all()


def get_by_idUsuario(session: Session, id_usuario: int) -> Optional[UsuarioModel]:
    return session.get(UsuarioModel, id_usuario)


def get_by_usuarioName(session: Session, usuario: str) -> Optional[UsuarioModel]:
    stmt = select(UsuarioModel).where(UsuarioModel.usuario == usuario.strip().upper())
    return session.exec(stmt).first()


def create(session: Session, user: UsuarioModel) -> UsuarioModel:
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def update(session: Session, user: UsuarioModel) -> UsuarioModel:
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def delete(session: Session, user: UsuarioModel) -> None:
    session.delete(user)
    session.commit()
