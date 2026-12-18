from typing import TYPE_CHECKING, List, Optional
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from models.usuario_model import UsuarioModel
    from models.oficinaMenu_model import OficinaMenuModel


class OficinaModel(SQLModel, table=True):
    __tablename__ = "Oficina"

    idOficina: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=120, unique=True, index=True, nullable=False)
    descripcion: Optional[str] = Field(default=None, max_length=255)
    color: str = Field(default="#00897b", max_length=20, nullable=False)
    activo: bool = Field(default=True, nullable=False)

    usuarios: List["UsuarioModel"] = Relationship(back_populates="oficina")
    permisos_menu: List["OficinaMenuModel"] = Relationship(
        back_populates="oficina",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )

    class Config:
        from_attributes = True
