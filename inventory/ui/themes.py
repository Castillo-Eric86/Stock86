# Paletas de color y hoja de estilos (QSS) de la interfaz.
#
# Cada tema define colores explícitos para fondo, texto, bordes y acento,
# así todos los widgets son legibles tanto en modo claro como oscuro.

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtGui import QColor, QPalette


# Conjunto de colores de un tema de la interfaz.
@dataclass(frozen=True, slots=True)
class Theme:
    # Conjunto de colores de un tema de la interfaz.

    id: str
    name: str
    background: str
    surface: str
    surfaceAlt: str
    text: str
    textMuted: str
    border: str
    accent: str
    accentHover: str
    accentText: str
    header: str
    hover: str
    lowStock: str
    lowStockText: str
    danger: str = "#d64545"
    dangerText: str = "#ffffff"


themes: dict[str, Theme] = {
    theme.id: theme
    for theme in (
        Theme(
            id="light",
            name="Claro",
            background="#f4f6fb",
            surface="#ffffff",
            surfaceAlt="#eef2fa",
            text="#1f2937",
            textMuted="#5b6472",
            border="#c9d2e3",
            accent="#3563e9",
            accentHover="#2b52c4",
            accentText="#ffffff",
            header="#e8edf7",
            hover="#e0e8f9",
            lowStock="#ffe1e1",
            lowStockText="#8a1c1c",
        ),
        Theme(
            id="light-blue",
            name="Claro · azul",
            background="#eef4fb",
            surface="#ffffff",
            surfaceAlt="#ddebf7",
            text="#132538",
            textMuted="#46617a",
            border="#b7cde0",
            accent="#1d6fb8",
            accentHover="#175a96",
            accentText="#ffffff",
            header="#cfe3f5",
            hover="#d6e9f7",
            lowStock="#ffe3d6",
            lowStockText="#7a2e00",
        ),
        Theme(
            id="light-green",
            name="Claro · verde",
            background="#f1f8f1",
            surface="#ffffff",
            surfaceAlt="#e3f1e3",
            text="#1b2e1b",
            textMuted="#4d6a4d",
            border="#c0d8c0",
            accent="#2e7d32",
            accentHover="#256628",
            accentText="#ffffff",
            header="#d6ead6",
            hover="#dcefdc",
            lowStock="#ffe4d6",
            lowStockText="#7a2e00",
        ),
        Theme(
            id="dark",
            name="Oscuro",
            background="#1e2430",
            surface="#262e3d",
            surfaceAlt="#2d3647",
            text="#e6e9ef",
            textMuted="#a8b3c4",
            border="#3a465c",
            accent="#7fa8f5",
            accentHover="#93b8ff",
            accentText="#0b1320",
            header="#33405a",
            hover="#3a465c",
            lowStock="#5a2a2a",
            lowStockText="#ffd7d7",
        ),
        Theme(
            id="dark-blue",
            name="Oscuro · azul",
            background="#131b2a",
            surface="#1a2536",
            surfaceAlt="#213047",
            text="#e7eef8",
            textMuted="#9fb2cc",
            border="#2e425f",
            accent="#5aa8ff",
            accentHover="#7dbaff",
            accentText="#081422",
            header="#243650",
            hover="#2a3d58",
            lowStock="#5a2530",
            lowStockText="#ffd6dd",
        ),
        Theme(
            id="dark-violet",
            name="Oscuro · violeta",
            background="#1c1826",
            surface="#251f33",
            surfaceAlt="#2f2742",
            text="#eee9f8",
            textMuted="#b3a8cc",
            border="#453a5e",
            accent="#a98bff",
            accentHover="#bda6ff",
            accentText="#140f22",
            header="#382d4f",
            hover="#3d3157",
            lowStock="#55263f",
            lowStockText="#ffd6ea",
        ),
        Theme(
            id="high-contrast",
            name="Alto contraste",
            background="#000000",
            surface="#0d0d0d",
            surfaceAlt="#1a1a1a",
            text="#ffffff",
            textMuted="#d6d6d6",
            border="#ffffff",
            accent="#ffd400",
            accentHover="#ffe14d",
            accentText="#000000",
            header="#222222",
            hover="#333333",
            lowStock="#7a0000",
            lowStockText="#ffffff",
        ),
    )
}

# Alias de los ids viejos en español: si alguien tiene un config.ini previo,
# sigue funcionando sin tener que editarlo a mano.
_aliases = {
    "claro": "light",
    "claro-azul": "light-blue",
    "claro-verde": "light-green",
    "oscuro": "dark",
    "oscuro-azul": "dark-blue",
    "oscuro-violeta": "dark-violet",
    "alto-contraste": "high-contrast",
}


def getTheme(themeId: str) -> Theme:
    # Devuelve el tema pedido o el oscuro si el id no existe.
    key = (themeId or "").strip().lower()
    return themes.get(_aliases.get(key, key), themes["dark"])


def buildStylesheet(theme: Theme) -> str:
    # Genera el QSS del tema. Los bordes son casi rectos, estilo ERP.
    return f"""
    QMainWindow, QDialog {{
        background-color: {theme.background};
    }}
    QWidget {{
        color: {theme.text};
    }}
    QLabel {{
        color: {theme.text};
        background: transparent;
    }}
    QToolBar {{
        background-color: {theme.surface};
        border-bottom: 1px solid {theme.border};
        spacing: 6px;
        padding: 6px;
    }}
    QToolBar QToolButton {{
        color: {theme.text};
        background: transparent;
        border: 1px solid transparent;
        border-radius: 2px;
        padding: 5px 9px;
    }}
    QToolBar QToolButton:hover {{
        background-color: {theme.hover};
        border-color: {theme.border};
    }}
    QToolBar QToolButton:checked {{
        background-color: {theme.accent};
        color: {theme.accentText};
        border-color: {theme.accent};
    }}
    QTabWidget::pane {{
        border: 1px solid {theme.border};
        background: {theme.background};
    }}
    QTabBar::tab {{
        background: {theme.surface};
        color: {theme.text};
        padding: 8px 18px;
        border: 1px solid {theme.border};
        border-bottom: none;
        margin-right: -1px;
    }}
    QTabBar::tab:selected {{
        background: {theme.accent};
        color: {theme.accentText};
    }}
    QTabBar::tab:hover:!selected {{
        background: {theme.hover};
    }}
    QGroupBox {{
        border: 1px solid {theme.border};
        border-radius: 2px;
        margin-top: 10px;
        padding: 10px 8px 8px 8px;
        color: {theme.text};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 4px;
        color: {theme.text};
        font-weight: 600;
    }}
    QListWidget {{
        background: {theme.surface};
        color: {theme.text};
        border: 1px solid {theme.border};
        selection-background-color: {theme.accent};
        selection-color: {theme.accentText};
    }}
    QStatusBar {{
        background-color: {theme.background};
        color: {theme.textMuted};
    }}
    QMenuBar {{
        background-color: {theme.surface};
        color: {theme.text};
    }}
    QMenuBar::item:selected {{
        background-color: {theme.hover};
    }}
    QMenu {{
        background-color: {theme.surface};
        color: {theme.text};
        border: 1px solid {theme.border};
    }}
    QMenu::item:selected {{
        background-color: {theme.accent};
        color: {theme.accentText};
    }}
    QTableView, QTableWidget, QTreeView, QListView {{
        background-color: {theme.surface};
        alternate-background-color: {theme.surfaceAlt};
        color: {theme.text};
        gridline-color: {theme.border};
        border: 1px solid {theme.border};
        selection-background-color: {theme.accent};
        selection-color: {theme.accentText};
    }}
    QTableView::item, QTableWidget::item {{
        padding: 4px;
    }}
    QHeaderView::section {{
        background-color: {theme.header};
        color: {theme.text};
        padding: 6px;
        border: none;
        border-right: 1px solid {theme.border};
        border-bottom: 1px solid {theme.border};
        font-weight: 600;
    }}
    QTableCornerButton::section {{
        background-color: {theme.header};
        border: 1px solid {theme.border};
    }}
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
        background-color: {theme.surface};
        color: {theme.text};
        border: 1px solid {theme.border};
        border-radius: 2px;
        padding: 4px 8px;
        selection-background-color: {theme.accent};
        selection-color: {theme.accentText};
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
        border: 1px solid {theme.accent};
    }}
    QComboBox QAbstractItemView {{
        background-color: {theme.surface};
        color: {theme.text};
        selection-background-color: {theme.accent};
        selection-color: {theme.accentText};
        border: 1px solid {theme.border};
    }}
    QPushButton {{
        background-color: {theme.surface};
        color: {theme.text};
        border: 1px solid {theme.border};
        border-radius: 2px;
        padding: 6px 12px;
    }}
    QPushButton:hover {{
        background-color: {theme.hover};
    }}
    QPushButton:disabled {{
        color: {theme.textMuted};
        background-color: {theme.background};
    }}
    QPushButton#primary {{
        background-color: {theme.accent};
        color: {theme.accentText};
        border: none;
        font-weight: 600;
    }}
    QPushButton#primary:hover {{
        background-color: {theme.accentHover};
    }}
    QPushButton#danger {{
        background-color: {theme.danger};
        color: {theme.dangerText};
        border: none;
    }}
    QCheckBox {{
        color: {theme.text};
        spacing: 6px;
    }}
    QToolTip {{
        background-color: {theme.surface};
        color: {theme.text};
        border: 1px solid {theme.border};
        padding: 4px;
    }}
    QScrollBar:vertical {{
        background: {theme.background};
        width: 12px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: {theme.border};
        border-radius: 6px;
        min-height: 24px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {theme.textMuted};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollBar:horizontal {{
        background: {theme.background};
        height: 12px;
        margin: 0;
    }}
    QScrollBar::handle:horizontal {{
        background: {theme.border};
        border-radius: 6px;
        min-width: 24px;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0;
    }}
    """


def buildPalette(theme: Theme) -> QPalette:
    # Paleta nativa para lo que Qt dibuja fuera del QSS (placeholders, etc.).
    colors = {
        QPalette.ColorRole.Window: theme.background,
        QPalette.ColorRole.WindowText: theme.text,
        QPalette.ColorRole.Base: theme.surface,
        QPalette.ColorRole.AlternateBase: theme.surfaceAlt,
        QPalette.ColorRole.Text: theme.text,
        QPalette.ColorRole.Button: theme.surface,
        QPalette.ColorRole.ButtonText: theme.text,
        QPalette.ColorRole.ToolTipBase: theme.surface,
        QPalette.ColorRole.ToolTipText: theme.text,
        QPalette.ColorRole.Highlight: theme.accent,
        QPalette.ColorRole.HighlightedText: theme.accentText,
        QPalette.ColorRole.PlaceholderText: theme.textMuted,
        QPalette.ColorRole.BrightText: theme.danger,
    }
    palette = QPalette()
    for role, color in colors.items():
        palette.setColor(role, QColor(color))

    for role in (
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
        QPalette.ColorRole.WindowText,
    ):
        palette.setColor(
            QPalette.ColorGroup.Disabled, role, QColor(theme.textMuted)
        )
    return palette


def applyTheme(app, themeId: str) -> Theme:
    # Aplica hoja de estilos y paleta a la aplicación. Devuelve el tema.
    theme = getTheme(themeId)
    app.setStyleSheet(buildStylesheet(theme))
    app.setPalette(buildPalette(theme))
    return theme
