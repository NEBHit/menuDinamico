from typing import List, Optional
from sqlmodel import Session
from models.oficina_model import OficinaModel
from repositories import oficina_repo


class OficinaService:
    def __init__(self, session: Session):
        self.session = session

    def listar_oficinas(self, solo_activas: bool = False) -> List[OficinaModel]:
        return oficina_repo.get_all(self.session, solo_activas=solo_activas)

    def obtener_por_id(self, id_oficina: int) -> Optional[OficinaModel]:
        return oficina_repo.get_by_id(self.session, id_oficina)

    def crear_oficina(self, nombre: str, descripcion: Optional[str] = None) -> Optional[OficinaModel]:
        nombre_limpio = nombre.strip().upper()
        if oficina_repo.get_by_nombre(self.session, nombre_limpio):
            return None
        nueva = OficinaModel(
            nombre=nombre_limpio,
            descripcion=descripcion.strip().upper() if descripcion and descripcion.strip() else None,
            activo=True,
        )
        return oficina_repo.create(self.session, nueva)

    def actualizar_oficina(
        self,
        id_oficina: int,
        nombre: str,
        descripcion: Optional[str] = None,
        activo: bool = True,
    ) -> Optional[OficinaModel]:
        oficina = oficina_repo.get_by_id(self.session, id_oficina)
        if not oficina:
            return None
        oficina.nombre = nombre.strip().upper()
        oficina.descripcion = descripcion.strip().upper() if descripcion and descripcion.strip() else None
        oficina.activo = activo
        return oficina_repo.update(self.session, oficina)

    def eliminar_oficina(self, id_oficina: int) -> str:
        oficina = oficina_repo.get_by_id(self.session, id_oficina)
        if not oficina:
            return "no existe"
        if oficina.nombre.upper() == "SISTEMAS":
            return "protegida"
        if oficina_repo.count_usuarios_asociados(self.session, id_oficina) > 0:
            return "relacionado"
        try:
            oficina_repo.delete(self.session, oficina)
            return "exito"
        except Exception:
            self.session.rollback()
            return "relacionado"
