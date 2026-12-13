# Compilar Stock86

Python no genera un binario nativo: se usa **PyInstaller**, que empaqueta el
intérprete, PySide6 y el código en una carpeta ejecutable.

## Scripts

| Sistema         | Comando              | Resultado                        |
|-----------------|----------------------|----------------------------------|
| Ubuntu / Debian | `packaging/build.sh` | `dist/Stock86/Stock86`           |
| Windows         | `packaging\build.ps1`| `dist\Stock86\Stock86.exe`        |
| macOS           | `packaging/build.sh` | `dist/Stock86.app`               |

Los scripts usan el `.venv` del proyecto, instalan `requirements-dev.txt` y
llaman a la especificación `packaging/stock86.spec`.

## Compilar a mano

```bash
source .venv/bin/activate
pip install -r requirements-dev.txt
pyinstaller --noconfirm --clean packaging/stock86.spec
```

## GitHub Actions

El workflow `.github/workflows/build.yml` corre solo:

- **Push a `main`**: compila en Ubuntu 22.04, Windows, macOS Intel y macOS
  Apple Silicon, y deja los paquetes como artefactos en **Actions**
  (requieren cuenta de GitHub y expiran a los 90 días).
- **Push de un tag `v*`**: además publica una **Release** pública con
  `Stock86-linux.tar.gz`, `Stock86-windows.zip`, `Stock86-macos-intel.zip` y
  `Stock86-macos-arm.zip`.

Para publicar una versión:

```bash
git tag -a v0.1.0 -m "Stock86 0.1.0"
git push origin v0.1.0
```

El tag tiene que empezar con `v` y conviene que coincida con `__version__` en
`inventory/__init__.py` y con `CFBundleShortVersionString` del `.spec`.
También se puede disparar el workflow a mano desde **Actions → Build → Run
workflow**.

## Notas

- No hay compilación cruzada: cada sistema operativo compila el suyo.
- Se genera una carpeta (`onedir`) en vez de un archivo único: en equipos viejos
  arranca mucho más rápido porque no descomprime todo en cada inicio.
- En Linux se compila en Ubuntu 22.04 para que sea compatible con más
  distribuciones. En equipos muy viejos con glibc anterior a 2.35, compilá en
  ese mismo equipo o ejecutá desde el código fuente.
- `build/` y `dist/` están en `.gitignore`: no se suben al repositorio.
