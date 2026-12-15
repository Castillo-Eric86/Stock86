# -*- mode: python ; coding: utf-8 -*-
"""Especificación de PyInstaller para empaquetar el inventario.

Genera una carpeta (onedir) en vez de un archivo único: arranca mucho más
rápido en equipos viejos porque no descomprime todo en cada inicio.
"""

import sys
from pathlib import Path

projectRoot = Path(SPECPATH).parent

# Se excluyen módulos de Qt que la app no usa para achicar el paquete.
excludes = [
    "PySide6.Qt3DAnimation",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DExtras",
    "PySide6.Qt3DInput",
    "PySide6.Qt3DLogic",
    "PySide6.Qt3DRender",
    "PySide6.QtBluetooth",
    "PySide6.QtCharts",
    "PySide6.QtDataVisualization",
    "PySide6.QtDesigner",
    "PySide6.QtGraphs",
    "PySide6.QtHelp",
    "PySide6.QtHttpServer",
    "PySide6.QtLocation",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtNetworkAuth",
    "PySide6.QtNfc",
    "PySide6.QtOpenGLWidgets",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "PySide6.QtPositioning",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtQuick3D",
    "PySide6.QtQuickControls2",
    "PySide6.QtQuickWidgets",
    "PySide6.QtRemoteObjects",
    "PySide6.QtScxml",
    "PySide6.QtSensors",
    "PySide6.QtSerialBus",
    "PySide6.QtSerialPort",
    "PySide6.QtSpatialAudio",
    "PySide6.QtSql",
    "PySide6.QtStateMachine",
    "PySide6.QtTest",
    "PySide6.QtTextToSpeech",
    "PySide6.QtWebChannel",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebSockets",
    "tkinter",
    "unittest",
    "pytest",
]

analysis = Analysis(
    [str(projectRoot / "main.py")],
    pathex=[str(projectRoot)],
    binaries=[],
    datas=[(str(projectRoot / "config.example.ini"), ".")],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)

# Se descartan traducciones de Qt (usamos nuestro propio i18n) y plugins que
# la app no usa: menos peso y arranque más rápido en equipos viejos.
_unused_plugins = ("tls", "networkinformation", "generic", "iconengines")


def _keep(entry) -> bool:
    """Filtra las traducciones y los complementos de Qt que el ejecutable no usa."""
    target = entry[1].replace("\\", "/").lower()
    if "translations/" in target or target.endswith("translations"):
        return False
    return not any(f"/plugins/{name}/" in target for name in _unused_plugins)


analysis.datas = [entry for entry in analysis.datas if _keep(entry)]
analysis.binaries = [entry for entry in analysis.binaries if _keep(entry)]

pyz = PYZ(analysis.pure)

exe = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="Stock86",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
)

collection = COLLECT(
    exe,
    analysis.binaries,
    analysis.datas,
    strip=False,
    upx=False,
    name="Stock86",
)

if sys.platform == "darwin":
    app = BUNDLE(
        collection,
        name="Stock86.app",
        bundle_identifier="com.castilloeric86.stock86",
        info_plist={
            "NSHighResolutionCapable": True,
            "CFBundleShortVersionString": "0.3.1",
        },
    )
