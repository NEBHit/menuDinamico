import re
from typing import List, Optional
from sqlmodel import Session
from models.oficina_model import OficinaModel
from repositories import oficina_repo

PALETA_COLORES_OFICINA = [
    "#be1574",  # Magenta municipal
    "#00897b",  # Verde azulado (teal)
    "#1d4ed8",  # Azul
    "#d97706",  # Ámbar / naranja
    "#7c3aed",  # Violeta
    "#15803d",  # Verde esmeralda
    "#0284c7",  # Azul celeste
    "#0e7490",  # Cian oscuro
    "#4f46e5",  # Índigo
    "#b45309",  # Terracota
    "#0f766e",  # Petróleo
    "#475569",  # Pizarra
]

_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


class OficinaService:
    def __init__(self, session: Session):
        self.session = session

    @staticmethod
    def normalizar_color(color: Optional[str], fallback: str = "#00897b") -> str:
        if color and _HEX_COLOR_RE.match(color.strip()):
            return color.strip().lower()
        return fallback

    def sugerir_proximo_color(self) -> str:
        usados = {
            (o.color or "").strip().lower()
            for o in oficina_repo.get_all(self.session)
        }
        for c in PALETA_COLORES_OFICINA:
            if c.lower() not in usados:
                return c
        return PALETA_COLORES_OFICINA[len(usados) % len(PALETA_COLORES_OFICINA)]

    def listar_oficinas(self, solo_activas: bool = False) -> List[OficinaModel]:
        return oficina_repo.get_all(self.session, solo_activas=solo_activas)

    def obtener_por_id(self, id_oficina: int) -> Optional[OficinaModel]:
        return oficina_repo.get_by_id(self.session, id_oficina)

    def crear_oficina(
        self,
        nombre: str,
        descripcion: Optional[str] = None,
        color: Optional[str] = None,
    ) -> Optional[OficinaModel]:
        nombre_limpio = nombre.strip().upper()
        if oficina_repo.get_by_nombre(self.session, nombre_limpio):
            return None
        color_final = self.normalizar_color(color, fallback=self.sugerir_proximo_color())
        nueva = OficinaModel(
            nombre=nombre_limpio,
            descripcion=descripcion.strip().upper() if descripcion and descripcion.strip() else None,
            color=color_final,
            activo=True,
        )
        return oficina_repo.create(self.session, nueva)

    def actualizar_oficina(
        self,
        id_oficina: int,
        nombre: str,
        descripcion: Optional[str] = None,
        color: Optional[str] = None,
        activo: bool = True,
    ) -> Optional[OficinaModel]:
        oficina = oficina_repo.get_by_id(self.session, id_oficina)
        if not oficina:
            return None
        oficina.nombre = nombre.strip().upper()
        oficina.descripcion = descripcion.strip().upper() if descripcion and descripcion.strip() else None
        oficina.color = self.normalizar_color(color, fallback=oficina.color or "#00897b")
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
