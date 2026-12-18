# Proyecto Base: Menú Dinámico por Oficinas y Roles

Plantilla reutilizable basada en **FastAPI + SQLModel + MySQL + Jinja2** que resuelve autenticación con captcha y carga dinámica del menú lateral según la **Oficina** y el **Rol** del usuario.

## Esquema de Base de Datos (`menuDinamico`)
- `Oficina` (`idOficina`, `nombre`, `descripcion`, `activo`)
- `Rol` (`idRol`, `nombre`, `descripcion`, `activo`)
- `Usuario` (`idUsuario`, `usuario`, `clave`, `apellido`, `nombre`, `email`, `idOficina`, `idRol`, `activo`, auditoría)
- `Menu` (`idMenu`, `titulo`, `ruta`, `icono`, `grupo`, `orden`, `activo`)
- `OficinaMenu` — Relación ternaria con clave primaria compuesta `(idOficina, idRol, idMenu)`

## Puesta en marcha

1. Crear y activar el entorno virtual:
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Inicializar la base de datos (crea la BD `menuDinamico`, la oficina `SISTEMAS`, el rol `ADMIN` y el usuario `ADMIN`):
```powershell
python init_db.py
```

3. Levantar el servidor:
```powershell
uvicorn app:app --reload
```

- **Acceso inicial:** `http://127.0.0.1:8000/login`
- **Usuario:** `ADMIN` | **Contraseña:** `Verde14582!` | **Oficina:** `SISTEMAS` | **Rol:** `ADMIN`

## Personalización al reutilizar esta plantilla
- **Título de la aplicación en el banner:** actualizar el `<h3>` dentro de `<div class="col-md-8">` en `templates/layouts/layout.html` con el título correspondiente a cada aplicación (o parametrizarlo desde `APP_TITLE` / `APP_SUBTITLE` en `.env`).
- **Fondo / marca de agua del área de contenido (opcional):** configurable desde `.env` mediante `APP_BG_IMAGE` (por defecto `/static/imagenes/fondo.png`; dejar vacío `APP_BG_IMAGE=` para desactivarlo). Los estilos viven en `.zona-dinamica-bg` dentro de `static/css/estilos.css`.
