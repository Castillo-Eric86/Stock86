# Stock86

Stock86 es una app de escritorio para manejar el inventario de un almacén,
súper o local. La hice en Python con PySide6: sirve para cargar productos,
controlar stock y precios, y saber quién cambió qué.

Funciona sola (SQLite) o en varias cajas conectadas a un servidor
(PostgreSQL).

> **Aviso**: soy estudiante de programación, no un experto en Python. La app
> funciona y está probada, pero si la vas a usar en serio, revisá el código y
> hacé respaldos.

Versión actual: **0.1.0**

## Qué trae

- Productos con nombre, categoría, precio, cantidad, stock mínimo y código de
  barras.
- Aviso visual cuando algo está por agotarse.
- Cuentas de usuario con roles de admin y operador, cada una con su propio
  inventario.
- Búsqueda, filtros, orden y paginado.
- Importar y exportar CSV (sirve para abrir con Excel).
- Resumen con gráfico y respaldos de la base.
- Temas de color e idioma español/inglés.

## Cómo usarla

Necesitás Python 3.10 o superior.

### Ubuntu / Debian

```bash
sudo apt install python3 python3-venv python3-pip libxcb-cursor0 libxkbcommon-x11-0
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

### Windows

Instalá Python desde python.org (marcá "Add Python to PATH") y en PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### macOS

```bash
brew install python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

La primera vez la app pide crear la cuenta de administrador. Después podés
sumar usuarios desde **Crear cuenta** y administrarlos desde **Usuarios**.

## Varios usuarios

- **Misma PC**: funciona con SQLite sin configurar nada.
- **Varias PCs**: usá PostgreSQL. Copiá `config.example.ini` como `config.ini`
  y completá los datos del servidor.

## Descargas

Los ejecutables se publican en la sección **Releases** de este repositorio:
Linux (x86_64 y ARM64), Windows y macOS (Apple Silicon).

La interfaz usa Qt 6, así que necesita Windows 10/11 o versiones recientes de
Linux y macOS. Para Windows 7/8 hay una versión reducida en [`legacy/`](legacy/)
(Windows XP no es compatible).

## Licencia

MIT + Commons Clause: podés usarla, modificarla y compartirla gratis, incluso
en un comercio, pero no revenderla. Está todo en [LICENSE](LICENSE).

Hecho por **Castillo-Eric86**.
