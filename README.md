# Stock86

Stock86 es una app de escritorio para manejar el inventario de un almacén,
súper o local. La hice en Python con PySide6: sirve para cargar productos,
controlar stock y precios, y saber quién cambió qué.

La idea es que sea simple de usar en cualquier PC y que funcione tanto sola
(SQLite) como en varias cajas conectadas a un servidor (PostgreSQL).

> **Aviso**: soy estudiante de programación, no un experto en Python. La app
> funciona y está probada, pero si la vas a usar en serio, revisá el código y
> hacé respaldos.

Versión actual: **0.1.0**

## Qué trae

- Productos con nombre, categoría, precio, cantidad, stock mínimo y código de
  barras.
- Aviso visual cuando algo está por agotarse.
- Login de usuarios con roles de admin y operador.
- Búsqueda, filtros, orden y paginado para que no se trabe con muchos
  productos.
- Importar y exportar CSV (sirve para abrir con Excel).
- Resumen con gráfico y respaldos automáticos de la base.
- Temas de color e idioma español/inglés, configurables desde Ajustes.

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

La primera vez se crea el usuario `admin` con una contraseña aleatoria que
aparece una sola vez. Anotála y cambiala desde **Usuarios**.

## Varios usuarios

- **Misma PC**: funciona con SQLite sin configurar nada.
- **Varias PCs**: usá PostgreSQL. Copiá `config.example.ini` como `config.ini`,
  completá los datos del servidor y listo (la app crea las tablas sola).

## Descargas

Los ejecutables se publican en la sección **Releases** de este repositorio:
Linux (x86_64 y ARM64), Windows y macOS (Intel y Apple Silicon).

La interfaz usa Qt 6, así que necesita Windows 10/11 o versiones recientes de
Linux y macOS. Para Windows 7/8 hay una versión reducida en
[`legacy/`](legacy/) (Windows XP no es compatible).

Si querés compilarlos vos mismo, mirá [packaging/README.md](packaging/README.md).

## Pruebas

```bash
python -m unittest discover -v
```

## Licencia

MIT + Commons Clause: podés usarla, modificarla y compartirla gratis, incluso
en un comercio, pero no revenderla. Está todo en [LICENSE](LICENSE).

Hecho por **Castillo-Eric86**.
