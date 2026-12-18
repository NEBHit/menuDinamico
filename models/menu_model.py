from typing import TYPE_CHECKING, List, Optional
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from models.oficinaMenu_model import OficinaMenuModel
    from models.usuarioMenu_model import UsuarioMenuModel


class MenuModel(SQLModel, table=True):
    __tablename__ = "Menu"

    idMenu: Optional[int] = Field(default=None, primary_key=True)
    titulo: str = Field(max_length=120, nullable=False)
    ruta: str = Field(max_length=150, unique=True, index=True, nullable=False)
    icono: str = Field(default="fa-solid fa-circle-dot", max_length=80, nullable=False)
    orden: int = Field(default=1, nullable=False)
    activo: bool = Field(default=True, nullable=False)

    permisos_oficina: List["OficinaMenuModel"] = Relationship(
        back_populates="menu",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    permisos_usuario: List["UsuarioMenuModel"] = Relationship(
        back_populates="menu",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )

    class Config:
        from_attributes = True
