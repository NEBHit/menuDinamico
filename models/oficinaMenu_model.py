from typing import TYPE_CHECKING, Optional
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from models.oficina_model import OficinaModel
    from models.rol_model import RolModel
    from models.menu_model import MenuModel


class OficinaMenuModel(SQLModel, table=True):
    """
    Relación ternaria pura entre Oficina, Rol y Menu.
    Clave primaria compuesta: (idOficina, idRol, idMenu) — nunca NULL.
    """
    __tablename__ = "OficinaMenu"

    idOficina: int = Field(foreign_key="Oficina.idOficina", primary_key=True, nullable=False)
    idRol: int = Field(foreign_key="Rol.idRol", primary_key=True, nullable=False)
    idMenu: int = Field(foreign_key="Menu.idMenu", primary_key=True, nullable=False)

    oficina: Optional["OficinaModel"] = Relationship(back_populates="permisos_menu")
    rol: Optional["RolModel"] = Relationship(back_populates="permisos_menu")
    menu: Optional["MenuModel"] = Relationship(back_populates="permisos_oficina")

    class Config:
        from_attributes = True
