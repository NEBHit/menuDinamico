from typing import TYPE_CHECKING, List, Optional
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from models.usuarioMenu_model import UsuarioMenuModel


class RolModel(SQLModel, table=True):
    __tablename__ = "Rol"

    idRol: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=80, unique=True, index=True, nullable=False)
    descripcion: Optional[str] = Field(default=None, max_length=255)
    soloLectura: bool = Field(default=False, nullable=False)
    activo: bool = Field(default=True, nullable=False)

    permisos_usuario: List["UsuarioMenuModel"] = Relationship(back_populates="rol")

    class Config:
        from_attributes = True
