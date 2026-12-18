# Documentación del Modelo de Datos y Pantallas (`menuDinamico`)

## 1. Modelo Entidad-Relación

![Modelo Entidad-Relación](modelo_entidad_relacion.png)

### Relaciones y Cardinalidades

| Relación | Tabla intermedia | Cardinalidad | Descripción |
|---|---|---|---|
| **Oficina ↔ Menú** | `OficinaMenu(idOficina, idMenu)` | **N : N** | Define qué pantallas/opciones pertenecen a cada oficina. Un menú puede compartirse entre varias oficinas y una oficina puede tener muchos menús. |
| **Oficina → Usuario** | *(FK `Usuario.idOficina`)* | **1 : N** | Una oficina agrupa muchos usuarios; cada usuario pertenece obligatoriamente a una única oficina. |
| **Usuario ↔ Menú ↔ Rol** | `UsuarioMenu(idUsuario, idMenu, idRol)` | **N : N con Rol** | PK compuesta `(idUsuario, idMenu)` + FK `idRol`. Define qué menús de **su oficina** puede ver cada usuario y con qué rol (`ABM` o `Solo Lectura`). Si no existe fila, el usuario **no ve** esa pantalla ni puede ingresar por URL. |

---

## 2. Ejemplo Práctico de Funcionamiento

Supongamos la oficina **MESA DE ENTRADAS** con 3 menús asignados en `OficinaMenu`:
- *Gestión Reclamos*
- *Gestión Audiencias*
- *Reportes*

Para el usuario **PEPE** (asignado a *MESA DE ENTRADAS*), se cargan sus permisos en `UsuarioMenu`:

| Menú de su oficina | Registro en `UsuarioMenu` | Qué ve y puede hacer Pepe |
|---|---|---|
| Gestión Reclamos | `(Pepe, Gestión Reclamos, ADMIN)` | Lo ve en su menú y puede **ver, agregar, editar y eliminar** (ABM). |
| Gestión Audiencias | *(sin registro)* | **No lo ve** en el menú; si intenta entrar por URL lo redirige a `/acceso-denegado`. |
| Reportes | `(Pepe, Reportes, SOLOLECTURA)` | Lo ve en su menú en modo **Solo Lectura** (sin botones de modificación y con `POST/PUT/DELETE` bloqueados en el backend). |

---

## 3. Guía de Pantallas de Administración

1. **Oficinas (`/oficinas`)**
   - **Qué hacés:** alta, edición, baja y color identificador de cada oficina municipal.
   - **Relación:** cada **Usuario** pertenece a 1 oficina, y en **Opciones de Menú** elegís a qué oficina/s corresponde cada pantalla.

2. **Roles (`/roles`)**
   - **Qué hacés:** alta, edición y baja de roles indicando si son **ABM Completo** (`soloLectura = False`) o **Solo Lectura** (`soloLectura = True`).
   - **Relación:** los roles se asignan **por usuario y por pantalla** en **Permisos por Usuario** (un mismo usuario puede tener distinto rol en distintas pantallas).

3. **Opciones de Menú (`/menus`)**
   - **Qué hacés:** alta, edición, ordenamiento automático y baja de pantallas, asignando a qué **oficina/s** pertenece cada opción (el listado se agrupa visualmente por oficina).
   - **Relación:** asignar un menú a una oficina (`OficinaMenu`) lo deja disponible para esa oficina, pero nadie lo ve hasta habilitarlo por usuario en **Permisos por Usuario**.

4. **Usuarios (`/usuarios`)**
   - **Qué hacés:** alta, edición, cambio de contraseña y baja de usuarios, asignando a cada uno su única oficina.
   - **Relación:** desde el botón 🔑 (**Permisos**) de cada usuario accedés a **Permisos por Usuario** para elegir qué menús de su oficina puede ver y con qué rol.

5. **Permisos por Usuario (`/permisos-menu`)**
   - **Qué hacés:** seleccionás **Oficina → Usuario** y definís para cada menú disponible en esa oficina si el usuario tiene **No ver (Sin acceso)**, **ABM Completo** o **Solo Lectura**.
   - **Relación:** solo aparecen los menús previamente vinculados a esa oficina en **Opciones de Menú**. Los cambios aplican en tiempo real.
