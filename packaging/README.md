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

El repositorio usa dos workflows de GitHub Actions (`.github/workflows/`):

- **`ci.yml`**: corre las pruebas automáticas en cada push y pull request.
- **`build.yml`**: compila la aplicación con PyInstaller para Ubuntu, Windows
  y macOS. Cuando se publica un tag de versión (`v*`), los ejecutables se
  adjuntan automáticamente a la Release.

Los ejecutables se descargan desde la sección **Releases** del repositorio.

## Compatibilidad de los builds

| Archivo | Corre en |
|---|---|
| `Stock86-linux-x64.tar.gz` | Linux x86_64 con glibc 2.35+ (Ubuntu 22.04+, Debian 12+) |
| `Stock86-linux-old.tar.gz` | Linux x86_64 con glibc 2.31+ (Ubuntu 20.04+, Debian 11+) |
| `Stock86-linux-arm64.tar.gz` | Linux ARM64 (Raspberry Pi OS de 64 bits, servidores ARM) |
| `Stock86-windows.zip` | Windows 10/11 de 64 bits |
| `Stock86-macos-arm.zip` | macOS en Apple Silicon (si el runner está disponible) |

Mac Intel: compilá desde el código fuente (`packaging/build.sh`) en ese equipo.

No hay builds de Stock86 para Windows 7/8/XP ni para sistemas de 32 bits:
Qt 6 (la interfaz actual) no los soporta. Para Windows 7/8 existe la versión
reducida en `legacy/`; Windows XP no es compatible.

## Notas

- No hay compilación cruzada: cada sistema operativo compila el suyo.
- Se genera una carpeta (`onedir`) en vez de un archivo único: en equipos viejos
  arranca mucho más rápido porque no descomprime todo en cada inicio.
- En Linux se compila en Ubuntu 22.04 para que sea compatible con más
  distribuciones. En equipos muy viejos con glibc anterior a 2.35, compilá en
  ese mismo equipo o ejecutá desde el código fuente.
- `build/` y `dist/` están en `.gitignore`: no se suben al repositorio.
