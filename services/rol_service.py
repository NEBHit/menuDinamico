from typing import List, Optional
from sqlmodel import Session
from models.rol_model import RolModel
from repositories import rol_repo


class RolService:
    def __init__(self, session: Session):
        self.session = session

    def listar_roles(self, solo_activos: bool = False) -> List[RolModel]:
        return rol_repo.get_all(self.session, solo_activos=solo_activos)

    def obtener_por_id(self, id_rol: int) -> Optional[RolModel]:
        return rol_repo.get_by_id(self.session, id_rol)

    def crear_rol(
        self,
        nombre: str,
        descripcion: Optional[str] = None,
        solo_lectura: bool = False,
    ) -> Optional[RolModel]:
        nombre_limpio = nombre.strip().upper()
        if rol_repo.get_by_nombre(self.session, nombre_limpio):
            return None
        nuevo = RolModel(
            nombre=nombre_limpio,
            descripcion=descripcion.strip().upper() if descripcion and descripcion.strip() else None,
            soloLectura=solo_lectura,
            activo=True,
        )
        return rol_repo.create(self.session, nuevo)

    def actualizar_rol(
        self,
        id_rol: int,
        nombre: str,
        descripcion: Optional[str] = None,
        solo_lectura: bool = False,
        activo: bool = True,
    ) -> Optional[RolModel]:
        rol = rol_repo.get_by_id(self.session, id_rol)
        if not rol:
            return None
        rol.nombre = nombre.strip().upper()
        rol.descripcion = descripcion.strip().upper() if descripcion and descripcion.strip() else None
        rol.soloLectura = solo_lectura
        rol.activo = activo
        return rol_repo.update(self.session, rol)

    def eliminar_rol(self, id_rol: int) -> str:
        rol = rol_repo.get_by_id(self.session, id_rol)
        if not rol:
            return "no existe"
        if rol.nombre.upper() == "ADMIN":
            return "protegido"
        if rol_repo.count_permisos_asociados(self.session, id_rol) > 0:
            return "relacionado"
        try:
            rol_repo.delete(self.session, rol)
            return "exito"
        except Exception:
            self.session.rollback()
            return "relacionado"
