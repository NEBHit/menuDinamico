from typing import Dict, List, Optional, Tuple
from sqlmodel import Session
from models.menu_model import MenuModel
from models.oficina_model import OficinaModel
from repositories import menu_repo, oficinaMenu_repo, usuarioMenu_repo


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

    # ==========================
    # MENÚS POR OFICINA (OficinaMenu)
    # ==========================
    def listar_menus_de_oficina(self, id_oficina: int, solo_activos: bool = True) -> List[MenuModel]:
        return oficinaMenu_repo.get_menus_por_oficina(self.session, id_oficina, solo_activos=solo_activos)

    def obtener_mapa_oficinas_por_menu(self) -> Dict[int, List[OficinaModel]]:
        return oficinaMenu_repo.get_mapa_oficinas_por_menu(self.session)

    def agrupar_menus_por_oficina(
        self,
        oficinas: List[OficinaModel],
        filtro_oficina: Optional[int] = None,
    ) -> Tuple[List[dict], List[MenuModel], Dict[int, List[OficinaModel]], Dict[int, List[int]]]:
        """
        Devuelve:
          - grupos_oficina: lista de {'oficina': OficinaModel, 'menus': List[MenuModel]}
          - menus_sin_oficina: menús que todavía no están asignados a ninguna oficina
          - mapa_ofis_objs: {idMenu: [OficinaModel, ...]}
          - mapa_ofis_ids: {idMenu: [idOficina, ...]}
        """
        todos_menus = self.listar_menus()
        mapa_ofis_objs = self.obtener_mapa_oficinas_por_menu()
        mapa_ofis_ids = {
            id_menu: [o.idOficina for o in ofis]
            for id_menu, ofis in mapa_ofis_objs.items()
        }

        grupos_oficina = []
        for ofi in oficinas:
            if filtro_oficina and ofi.idOficina != filtro_oficina:
                continue
            menus_ofi = [
                m for m in todos_menus if ofi.idOficina in mapa_ofis_ids.get(m.idMenu, [])
            ]
            if menus_ofi or filtro_oficina == ofi.idOficina:
                grupos_oficina.append({"oficina": ofi, "menus": menus_ofi})

        menus_sin_oficina = []
        if not filtro_oficina:
            menus_sin_oficina = [
                m for m in todos_menus if not mapa_ofis_ids.get(m.idMenu)
            ]

        return grupos_oficina, menus_sin_oficina, mapa_ofis_objs, mapa_ofis_ids

    # ==========================
    # PERMISOS POR USUARIO (UsuarioMenu)
    # ==========================
    def listar_menus_usuario_dict(self, id_usuario: int, id_oficina: int) -> List[dict]:
        permisos = usuarioMenu_repo.get_permisos_de_usuario(self.session, id_usuario, id_oficina)
        return [
            {
                "idMenu": m.idMenu,
                "titulo": m.titulo,
                "ruta": m.ruta,
                "icono": m.icono,
                "orden": m.orden,
                "idRol": r.idRol,
                "rolNombre": r.nombre,
                "soloLectura": bool(r.soloLectura),
            }
            for m, r in permisos
        ]

    def obtener_mapa_roles_usuario(self, id_usuario: int) -> Dict[int, int]:
        return usuarioMenu_repo.get_mapa_roles_por_usuario(self.session, id_usuario)

    def guardar_permisos_usuario(self, id_usuario: int, id_oficina: int, permisos: Dict[int, int]) -> None:
        # Asegurar que solo se guarden menús pertenecientes a la oficina del usuario
        ids_menus_oficina = {m.idMenu for m in self.listar_menus_de_oficina(id_oficina, solo_activos=True)}
        permisos_validos = {
            int(id_menu): int(id_rol)
            for id_menu, id_rol in permisos.items()
            if int(id_menu) in ids_menus_oficina and int(id_rol) > 0
        }
        usuarioMenu_repo.reemplazar_permisos_usuario(self.session, id_usuario, permisos_validos)

    # ==========================
    # ABM DE OPCIONES DE MENÚ
    # ==========================
    def _reordenar_menus(
        self,
        menu_objetivo: Optional[MenuModel] = None,
        posicion_deseada: Optional[int] = None,
    ) -> None:
        todos = list(menu_repo.get_all(self.session))
        if menu_objetivo is not None:
            lista = [m for m in todos if m.idMenu != menu_objetivo.idMenu]
            destino = posicion_deseada if posicion_deseada and posicion_deseada > 0 else len(lista) + 1
            idx = max(0, min(destino - 1, len(lista)))
            lista.insert(idx, menu_objetivo)
        else:
            lista = todos

        for i, m in enumerate(lista, start=1):
            if m.orden != i or (menu_objetivo is not None and m is menu_objetivo):
                m.orden = i
                self.session.add(m)
        self.session.commit()

    def crear_menu(
        self,
        titulo: str,
        ruta: str,
        icono: str = "fa-solid fa-circle-dot",
        orden: Optional[int] = None,
        ids_oficinas: Optional[List[int]] = None,
    ) -> Optional[MenuModel]:
        ruta_norm = ruta.strip()
        if not ruta_norm.startswith("/"):
            ruta_norm = "/" + ruta_norm
        if menu_repo.get_by_ruta(self.session, ruta_norm):
            return None
        nuevo = MenuModel(
            titulo=titulo.strip().upper(),
            ruta=ruta_norm,
            icono=(icono.strip() if icono and icono.strip() else "fa-solid fa-circle-dot"),
            orden=max(1, orden) if orden and orden > 0 else self.obtener_proximo_orden(),
            activo=True,
        )
        self._reordenar_menus(menu_objetivo=nuevo, posicion_deseada=orden)
        self.session.refresh(nuevo)
        if ids_oficinas is not None:
            oficinaMenu_repo.reemplazar_oficinas_de_menu(self.session, nuevo.idMenu, ids_oficinas)
        return nuevo

    def actualizar_menu(
        self,
        id_menu: int,
        titulo: str,
        ruta: str,
        icono: str,
        orden: int,
        ids_oficinas: Optional[List[int]] = None,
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
        menu.activo = activo
        self._reordenar_menus(menu_objetivo=menu, posicion_deseada=max(1, orden))
        self.session.refresh(menu)
        if ids_oficinas is not None:
            oficinaMenu_repo.reemplazar_oficinas_de_menu(self.session, menu.idMenu, ids_oficinas)
        return menu

    def eliminar_menu(self, id_menu: int) -> str:
        menu = menu_repo.get_by_id(self.session, id_menu)
        if not menu:
            return "no existe"
        try:
            self.session.delete(menu)
            self.session.flush()
            self._reordenar_menus()
            return "exito"
        except Exception:
            self.session.rollback()
            return "relacionado"
