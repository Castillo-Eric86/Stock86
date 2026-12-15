"""Iconos de la barra de herramientas, con el color del tema activo."""

from PySide6.QtGui import QIcon, QPixmap

_paths = {
    "box": "M12 2 22 7.5V17L12 22 2 17V7.5Z M2 7.5 12 13 22 7.5 M12 13V22 M7 5 17 10.25",
    "new": "M12 4V20 M4 12H20",
    "edit": "M4 16 17 3Q18 2 19 3L21 5Q22 6 21 7L8 20 3 21Z M15 5 19 9",
    "delete": "M3 6H21 M9 6V3H15V6 M5 6 6 21H18L19 6 M10 10V17 M14 10V17",
    "refresh": "M20 10A8 8 0 1 0 19 16 M20 4V10H14",
    "summary": "M4 3V21H21 M9 16V11 M14 16V5 M19 16V8",
}


def icon(name: str, color: str) -> QIcon:
    """Dibuja el ícono solicitado con el color del tema activo."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 24 24">'
        f'<path d="{_paths[name]}" stroke="{color}" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>'
    )
    pixmap = QPixmap()
    pixmap.loadFromData(svg.encode(), "SVG")
    return QIcon(pixmap)
