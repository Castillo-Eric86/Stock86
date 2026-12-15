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

    @property
    def warning(self) -> str:
        """Elige el color del stock bajo según el fondo del tema."""
        return "#915600" if self.id.startswith("light") else "#ffca75"

    @property
    def empty(self) -> str:
        """Elige el color que identifica los productos agotados."""
        return "#aa2038" if self.id.startswith("light") else "#ff93a6"

    @property
    def available(self) -> str:
        """Elige el color de los productos que superan el mínimo."""
        return "#137254" if self.id.startswith("light") else "#75d9b3"



themes: dict[str, Theme] = {
    theme.id: theme
    for theme in (
        Theme(
            id="light",
            name="Claro",
            background="#f3f6fa",
            surface="#ffffff",
            surfaceAlt="#f7f9fc",
            text="#1f2937",
            textMuted="#5b6472",
            border="#c9d2e3",
            accent="#136e62",
            accentHover="#12584f",
            accentText="#ffffff",
            header="#eaf0f8",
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
            background="#101722",
            surface="#182231",
            surfaceAlt="#1c2839",
            text="#ecf2fa",
            textMuted="#a8b9cf",
            border="#304055",
            accent="#62dfc6",
            accentHover="#91eddb",
            accentText="#0b1320",
            header="#243349",
            hover="#304055",
            lowStock="#542d3b",
            lowStockText="#ffd0d9",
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
    QLabel#title, QLabel#brand {{
        font-size: 20px;
        font-weight: 700;
    }}
    QLabel#brand {{
        padding-right: 18px;
    }}
    QFrame#metric {{
        background-color: {theme.surface};
        border: 1px solid {theme.border};
        border-radius: 7px;
    }}
    QLabel#caption {{
        color: {theme.textMuted};
        font-weight: 500;
    }}
    QLabel#amount {{
        font-size: 19px;
        font-weight: 700;
    }}
    QLabel#amount[metric="value"] {{ color: {theme.accent}; }}
    QLabel#amount[metric="low"] {{ color: {theme.warning}; }}
    QLabel#amount[metric="out"] {{ color: {theme.empty}; }}
    QToolBar {{
        background-color: {theme.surface};
        border-bottom: 1px solid {theme.border};
        spacing: 6px;
        padding: 9px 16px;
    }}
    QToolBar QToolButton {{
        color: {theme.text};
        background: transparent;
        border: 1px solid transparent;
        border-radius: 5px;
        padding: 7px 10px;
    }}
    QToolBar QToolButton:hover {{
        background-color: {theme.hover};
        border-color: {theme.border};
    }}
    QToolBar QToolButton#primary {{
        background-color: {theme.accent};
        color: {theme.accentText};
        border-color: {theme.accent};
    }}
    QToolBar QToolButton#primary:hover {{
        background-color: {theme.accentHover};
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
        background: {theme.background};
        color: {theme.accent};
        font-weight: 600;
        border-bottom: 2px solid {theme.accent};
    }}
    QTabBar::tab:hover:!selected {{
        background: {theme.hover};
    }}
    QGroupBox {{
        border: 1px solid {theme.border};
        border-radius: 5px;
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
    QMenuBar::item {{ padding: 5px 12px; }}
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
        padding: 4px 8px;
    }}
    QHeaderView::section {{
        background-color: {theme.header};
        color: {theme.text};
        padding: 8px;
        border: none;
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
        border-radius: 5px;
        padding: 6px 8px;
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
        border-radius: 5px;
        padding: 7px 12px;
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
        padding: 4px 8px;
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
