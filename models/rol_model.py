from typing import TYPE_CHECKING, List, Optional
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from models.usuario_model import UsuarioModel
    from models.oficinaMenu_model import OficinaMenuModel


class RolModel(SQLModel, table=True):
    __tablename__ = "Rol"

    idRol: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=80, unique=True, index=True, nullable=False)
    descripcion: Optional[str] = Field(default=None, max_length=255)
    activo: bool = Field(default=True, nullable=False)

    usuarios: List["UsuarioModel"] = Relationship(back_populates="rol")
    permisos_menu: List["OficinaMenuModel"] = Relationship(
        back_populates="rol",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )

    class Config:
        from_attributes = True
