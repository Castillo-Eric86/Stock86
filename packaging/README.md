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

## Notas

- No hay compilación cruzada: cada sistema operativo compila el suyo.
- Se genera una carpeta (`onedir`) en vez de un archivo único: en equipos viejos
  arranca mucho más rápido porque no descomprime todo en cada inicio.
- En Linux se compila en Ubuntu 22.04 para que sea compatible con más
  distribuciones. En equipos muy viejos con glibc anterior a 2.35, compilá en
  ese mismo equipo o ejecutá desde el código fuente.
- `build/` y `dist/` están en `.gitignore`: no se suben al repositorio.
