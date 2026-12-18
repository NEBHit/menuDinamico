from typing import TYPE_CHECKING, Optional
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from models.oficina_model import OficinaModel
    from models.menu_model import MenuModel


class OficinaMenuModel(SQLModel, table=True):
    """
    Relación N:N entre Oficina y Menu.
    Clave primaria compuesta: (idOficina, idMenu).
    Define qué opciones de menú pertenecen a cada oficina.
    """
    __tablename__ = "OficinaMenu"

    idOficina: int = Field(foreign_key="Oficina.idOficina", primary_key=True, nullable=False)
    idMenu: int = Field(foreign_key="Menu.idMenu", primary_key=True, nullable=False)

    oficina: Optional["OficinaModel"] = Relationship(back_populates="permisos_menu")
    menu: Optional["MenuModel"] = Relationship(back_populates="permisos_oficina")

    class Config:
        from_attributes = True
