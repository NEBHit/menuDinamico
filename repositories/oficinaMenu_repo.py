from typing import List
from sqlmodel import Session, select
from models.oficinaMenu_model import OficinaMenuModel


def get_ids_menu_por_oficina_rol(session: Session, id_oficina: int, id_rol: int) -> List[int]:
    stmt = select(OficinaMenuModel.idMenu).where(
        (OficinaMenuModel.idOficina == id_oficina) & (OficinaMenuModel.idRol == id_rol)
    )
    return list(session.exec(stmt).all())


def reemplazar_permisos(session: Session, id_oficina: int, id_rol: int, ids_menu: List[int]) -> None:
    existentes = session.exec(
        select(OficinaMenuModel).where(
            (OficinaMenuModel.idOficina == id_oficina) & (OficinaMenuModel.idRol == id_rol)
        )
    ).all()
    for rel in existentes:
        session.delete(rel)
    session.flush()

    for id_menu in dict.fromkeys(ids_menu):
        session.add(
            OficinaMenuModel(
                idOficina=id_oficina,
                idRol=id_rol,
                idMenu=int(id_menu),
            )
        )
    session.commit()
