from collections import OrderedDict
from typing import Dict, List, Optional
from sqlmodel import Session
from models.menu_model import MenuModel
from repositories import menu_repo, oficinaMenu_repo


class MenuService:
    def __init__(self, session: Session):
        self.session = session

    def listar_menus(self, solo_activos: bool = False) -> List[MenuModel]:
        return menu_repo.get_all(self.session, solo_activos=solo_activos)

    def obtener_por_id(self, id_menu: int) -> Optional[MenuModel]:
        return menu_repo.get_by_id(self.session, id_menu)

    def obtener_por_ruta(self, ruta: str) -> Optional[MenuModel]:
        return menu_repo.get_by_ruta(self.session, ruta)

    def obtener_proximo_orden(self) -> int:
        return menu_repo.get_proximo_orden(self.session)

    def obtener_menus_usuario(self, id_oficina: int, id_rol: int) -> List[MenuModel]:
        return menu_repo.get_menus_por_oficina_rol(self.session, id_oficina, id_rol)

    def agrupar_menus_usuario(self, id_oficina: int, id_rol: int) -> Dict[str, List[dict]]:
        menus = self.obtener_menus_usuario(id_oficina, id_rol)
        grupos: Dict[str, List[dict]] = OrderedDict()
        for m in menus:
            grp = m.grupo or "GESTIÓN"
            if grp not in grupos:
                grupos[grp] = []
            grupos[grp].append(
                {
                    "idMenu": m.idMenu,
                    "titulo": m.titulo,
                    "ruta": m.ruta,
                    "icono": m.icono,
                    "grupo": grp,
                    "orden": m.orden,
                }
            )
        return grupos

    def obtener_ids_asignados(self, id_oficina: int, id_rol: int) -> List[int]:
        return oficinaMenu_repo.get_ids_menu_por_oficina_rol(self.session, id_oficina, id_rol)

    def guardar_permisos_oficina_rol(self, id_oficina: int, id_rol: int, ids_menu: List[int]) -> None:
        oficinaMenu_repo.reemplazar_permisos(self.session, id_oficina, id_rol, ids_menu)

    def crear_menu(
        self,
        titulo: str,
        ruta: str,
        icono: str = "fa-solid fa-circle-dot",
        grupo: str = "GESTIÓN",
        orden: Optional[int] = None,
    ) -> Optional[MenuModel]:
        ruta_norm = ruta.strip()
        if not ruta_norm.startswith("/"):
            ruta_norm = "/" + ruta_norm
        if menu_repo.get_by_ruta(self.session, ruta_norm):
            return None
        if not orden or orden <= 0:
            orden = self.obtener_proximo_orden()
        nuevo = MenuModel(
            titulo=titulo.strip().upper(),
            ruta=ruta_norm,
            icono=(icono.strip() if icono and icono.strip() else "fa-solid fa-circle-dot"),
            grupo=(grupo.strip().upper() if grupo and grupo.strip() else "GESTIÓN"),
            orden=orden,
            activo=True,
        )
        return menu_repo.create(self.session, nuevo)

    def actualizar_menu(
        self,
        id_menu: int,
        titulo: str,
        ruta: str,
        icono: str,
        grupo: str,
        orden: int,
        activo: bool = True,
    ) -> Optional[MenuModel]:
        menu = menu_repo.get_by_id(self.session, id_menu)
        if not menu:
            return None
        ruta_norm = ruta.strip()
        if not ruta_norm.startswith("/"):
            ruta_norm = "/" + ruta_norm
        menu.titulo = titulo.strip().upper()
        menu.ruta = ruta_norm
        menu.icono = icono.strip() if icono and icono.strip() else "fa-solid fa-circle-dot"
        menu.grupo = grupo.strip().upper() if grupo and grupo.strip() else "GESTIÓN"
        menu.orden = max(1, orden)
        menu.activo = activo
        return menu_repo.update(self.session, menu)

    def eliminar_menu(self, id_menu: int) -> str:
        menu = menu_repo.get_by_id(self.session, id_menu)
        if not menu:
            return "no existe"
        try:
            menu_repo.delete(self.session, menu)
            return "exito"
        except Exception:
            self.session.rollback()
            return "relacionado"
