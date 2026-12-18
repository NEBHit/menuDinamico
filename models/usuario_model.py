from datetime import datetime
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import Column, DateTime, func
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from models.oficina_model import OficinaModel
    from models.usuarioMenu_model import UsuarioMenuModel


class UsuarioModel(SQLModel, table=True):
    __tablename__ = "Usuario"

    idUsuario: Optional[int] = Field(default=None, primary_key=True)
    usuario: str = Field(nullable=False, max_length=50, unique=True, index=True)
    clave: str = Field(nullable=False, max_length=255)
    apellido: Optional[str] = Field(default=None, max_length=100)
    nombre: Optional[str] = Field(default=None, max_length=100)
    email: Optional[str] = Field(default=None, max_length=150)

    idOficina: int = Field(foreign_key="Oficina.idOficina", index=True, nullable=False)

    fechaCreacion: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime, server_default=func.now(), nullable=False),
    )
    fechaModificacion: Optional[datetime] = Field(
        default=None,
        sa_column=Column(
            DateTime,
            server_default=func.now(),
            onupdate=func.now(),
            nullable=False,
        ),
    )
    fechaUltimoLogin: Optional[datetime] = Field(default=None)
    activo: bool = Field(default=True, nullable=False)

    oficina: Optional["OficinaModel"] = Relationship(back_populates="usuarios")
    permisos_menu: List["UsuarioMenuModel"] = Relationship(
        back_populates="usuario",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )

    class Config:
        from_attributes = True
