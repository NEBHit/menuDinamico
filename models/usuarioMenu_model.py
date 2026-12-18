from typing import TYPE_CHECKING, Optional
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from models.usuario_model import UsuarioModel
    from models.menu_model import MenuModel
    from models.rol_model import RolModel


class UsuarioMenuModel(SQLModel, table=True):
    """
    Permiso de un Usuario sobre un Menu específico con su Rol asignado.
    Clave primaria compuesta: (idUsuario, idMenu) -> garantiza un único rol por pantalla.
    Si no existe registro para (idUsuario, idMenu), el usuario NO ve esa opción.
    """
    __tablename__ = "UsuarioMenu"

    idUsuario: int = Field(foreign_key="Usuario.idUsuario", primary_key=True, nullable=False)
    idMenu: int = Field(foreign_key="Menu.idMenu", primary_key=True, nullable=False)
    idRol: int = Field(foreign_key="Rol.idRol", index=True, nullable=False)

    usuario: Optional["UsuarioModel"] = Relationship(back_populates="permisos_menu")
    menu: Optional["MenuModel"] = Relationship(back_populates="permisos_usuario")
    rol: Optional["RolModel"] = Relationship(back_populates="permisos_usuario")

    class Config:
        from_attributes = True
