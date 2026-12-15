# Ventana principal del inventario (PySide6).

from __future__ import annotations

import configparser
import csv
from html import escape

from PySide6.QtCore import QAbstractTableModel, QSize, Qt
from PySide6.QtGui import QAction, QBrush, QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QTableView,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from .. import backup as backupModule
from ..auth import AuthError, AuthService
from ..config import Config
from ..csv_io import exportCsv, importCsv
from ..db import Database
from ..i18n import currentLanguage, languages, setLanguage, tr
from ..models import Product, User
from ..preferences import PreferencesService
from ..repository import DuplicateError, InventoryRepository, NotFoundError
from .icons import icon
from .overview import Overview, money
from .product_dialog import ProductDialog
from .recovery import QuestionDialog
from .summary_dialog import SummaryDialog
from .themes import Theme, applyTheme, getTheme, themes
from .users_dialog import UsersDialog

# (clave de fila, título, ancho, clave de orden en el repositorio)
columns = (
    ("item_id", "ID", 60, "id"),
    ("name", "Nombre", 228, "name"),
    ("category", "Categoría", 130, "category"),
    ("price", "Precio", 112, "price"),
    ("quantity", "Cantidad", 96, "quantity"),
    ("min_stock", "Stock mín.", 108, "min_stock"),
    ("status", "Estado", 117, "status"),
    ("barcode", "Código de barras", 150, "barcode"),
    ("updated_at", "Actualizado", 150, "updated"),
)


def _themeIcon(theme: Theme) -> QIcon:
    # Muestra de colores del tema para el selector de Ajustes.
    pixmap = QPixmap(64, 24)
    painter = QPainter(pixmap)
    painter.fillRect(0, 0, 20, 24, QColor(theme.background))
    painter.fillRect(20, 0, 20, 24, QColor(theme.surface))
    painter.fillRect(40, 0, 24, 24, QColor(theme.accent))
    painter.setPen(QColor(theme.border))
    painter.drawRect(0, 0, 63, 23)
    painter.end()
    return QIcon(pixmap)


# Modelo de tabla respaldado por las filas de la página actual.
class InventoryModel(QAbstractTableModel):
    # Modelo de tabla respaldado por las filas de la página actual.

    # Arranca con la tabla vacía y el tema recibido.
    def __init__(self, theme: Theme, parent=None):
        super().__init__(parent)
        self.rows: list = []
        self.theme = theme

    def setTheme(self, theme: Theme) -> None:
        # Cambia los colores y avisa a la vista que vuelva a pintar.
        self.theme = theme
        if self.rows:
            self.dataChanged.emit(
                self.index(0, 0),
                self.index(len(self.rows) - 1, len(columns) - 1),
            )

    # Reemplaza las filas de la página actual.
    def setRows(self, rows) -> None:
        self.beginResetModel()
        self.rows = list(rows)
        self.endResetModel()

    # Fila completa de la posición indicada.
    def rowData(self, index: int):
        return self.rows[index]

    # Id del producto que está en esa posición.
    def idAt(self, index: int) -> int:
        return int(self.rows[index]["item_id"])

    # Cantidad de filas que debe dibujar la vista.
    def rowCount(self, parent=None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.rows)

    # Cantidad de columnas definidas.
    def columnCount(self, parent=None) -> int:
        return 0 if parent is not None and parent.isValid() else len(columns)

    # Texto, colores y alineación que la vista pide para cada celda.
    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        row = self.rows[index.row()]
        key = columns[index.column()][0]
        if role == Qt.ItemDataRole.DisplayRole:
            if key == "price":
                return money(row["price"])
            if key == "barcode":
                return row["barcode"] or ""
            if key == "status":
                if not row["quantity"]:
                    return "●  " + tr("Sin stock")
                if row["quantity"] <= row["min_stock"]:
                    return "●  " + tr("Stock bajo")
                return "●  " + tr("Disponible")
            return str(row[key])
        if key == "status" and role == Qt.ItemDataRole.ForegroundRole:
            color = self.theme.available
            if not row["quantity"]:
                color = self.theme.empty
            elif row["quantity"] <= row["min_stock"]:
                color = self.theme.warning
            return QBrush(QColor(color))
        if role == Qt.ItemDataRole.TextAlignmentRole:
            if key in ("item_id", "price", "quantity", "min_stock"):
                return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        return None

    # Títulos de las columnas de la tabla.
    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return tr(columns[section][1])
        if (
            orientation == Qt.Orientation.Horizontal
            and role == Qt.ItemDataRole.TextAlignmentRole
        ):
            return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        return None


# Ventana con la tabla del inventario y la pestaña de ajustes.
class InventoryWindow(QMainWindow):
    # Ventana con la tabla del inventario y la pestaña de ajustes.

    # Prepara el estado de la ventana y arma toda la interfaz.
    def __init__(
        self,
        db: Database,
        repository: InventoryRepository,
        auth: AuthService,
        preferences: PreferencesService,
        user: User,
        config: Config,
    ):
        super().__init__()
        self.db = db
        self.repository = repository
        self.auth = auth
        self.preferences = preferences
        self.user = user
        self.config = config
        saved = preferences.all(user.id)
        self.theme = getTheme(saved.get("theme", config.theme))
        self.confirmExit = saved.get("confirm_exit", config.confirmExit)
        self.page = 1
        pageSize = saved.get("page_size", config.pageSize)
        self.perPage = max(10, min(500, pageSize)) if isinstance(pageSize, int) else 50
        self.sortBy = saved.get("sort_by", "id")
        self.descending = bool(saved.get("sort_descending", True))
        defaultColumns = [column[0] for column in columns]
        selected = saved.get("visible_columns", defaultColumns)
        if not isinstance(selected, list):
            selected = defaultColumns
        self.visibleColumns = [
            key for key in defaultColumns if key in selected
        ] or defaultColumns
        savedWidths = saved.get("column_widths", {})
        self.columnWidths = savedWidths if isinstance(savedWidths, dict) else {}
        self.totalPages = 1
        # Cuando se cambia el idioma se recrea la ventana; esta bandera evita
        # que el cierre dispare la confirmación o un respaldo.
        self._restarting = False
        # Caché de totales: se recalcula solo cuando cambia el inventario.
        self._statsCache: dict[str, float] | None = None

        self.setWindowTitle(f"Stock86 - {user.username} ({user.role})")
        self.resize(1280, 720)

        self._createActions()
        self._createMenus()
        self._createToolbar()
        self._createCentral()

        self.statusLabel = QLabel()
        self.statusLabel.setTextFormat(Qt.TextFormat.PlainText)
        self.statusLabel.setObjectName("caption")
        self.statusBar().addWidget(self.statusLabel)

        self._invalidateStatistics()
        self._loadCategories()
        self._restoreFilters(saved)
        self._applyVisibleColumns()
        self._applyColumnWidths()
        self._loadPage()

    # ------------------------------------------------------------- UI
    def _createActions(self) -> None:
        self.newAction = QAction(tr("Nuevo producto"), self)
        self.newAction.setShortcut("Ctrl+N")
        self.newAction.triggered.connect(lambda: self._newProduct())

        self.editAction = QAction(tr("Editar"), self)
        self.editAction.setShortcut("Ctrl+E")
        self.editAction.triggered.connect(lambda: self._editProduct())

        self.deleteAction = QAction(tr("Eliminar"), self)
        self.deleteAction.setShortcut("Del")
        self.deleteAction.triggered.connect(lambda: self._deleteProduct())

        self.refreshAction = QAction(tr("Actualizar"), self)
        self.refreshAction.setShortcut("F5")
        self.refreshAction.triggered.connect(self._refresh)

        self.importAction = QAction(tr("Importar CSV…"), self)
        self.importAction.triggered.connect(lambda: self._importCsv())

        self.exportAction = QAction(tr("Exportar CSV…"), self)
        self.exportAction.triggered.connect(lambda: self._exportCsv())

        self.backupAction = QAction(tr("Crear respaldo"), self)
        self.backupAction.triggered.connect(lambda: self._createBackup())

        self.summaryAction = QAction(tr("Resumen…"), self)
        self.summaryAction.triggered.connect(lambda: self._showSummary())

        self.usersAction = QAction(tr("Usuarios…"), self)
        self.usersAction.triggered.connect(lambda: self._manageUsers())

        self.exitAction = QAction(tr("Salir"), self)
        self.exitAction.setShortcut("Ctrl+Q")
        self.exitAction.triggered.connect(lambda: self.close())

    # Arma los menús Archivos y Administración.
    def _createMenus(self) -> None:
        menuStrip = self.menuBar()

        filesMenu = menuStrip.addMenu(tr("Archivos"))
        filesMenu.addAction(self.importAction)
        filesMenu.addAction(self.exportAction)
        if self.user.isAdmin and self.db.backend == "sqlite":
            filesMenu.addSeparator()
            filesMenu.addAction(self.backupAction)
        filesMenu.addSeparator()
        filesMenu.addAction(self.exitAction)

        adminMenu = menuStrip.addMenu(tr("Administración"))
        adminMenu.addAction(self.summaryAction)
        if self.user.isAdmin:
            adminMenu.addAction(self.usersAction)

    # Deja arriba solo las acciones del día a día.
    def _createToolbar(self) -> None:
        toolbar = QToolBar("Stock86")
        toolbar.setMovable(False)
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        toolbar.setIconSize(QSize(18, 18))
        self.addToolBar(toolbar)
        self.brandIcon = QLabel()
        toolbar.addWidget(self.brandIcon)
        title = QLabel("Stock86")
        title.setObjectName("brand")
        toolbar.addWidget(title)
        for action in (
            self.newAction,
            self.editAction,
            self.deleteAction,
            self.refreshAction,
        ):
            toolbar.addAction(action)
        toolbar.widgetForAction(self.newAction).setObjectName("primary")
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        toolbar.addWidget(spacer)
        toolbar.addAction(self.summaryAction)
        self._updateIcons()

    def _updateIcons(self) -> None:
        """Actualiza el ícono de la ventana y los de la barra con los colores del tema."""
        logo = icon("box", self.theme.accent)
        self.setWindowIcon(logo)
        self.brandIcon.setPixmap(logo.pixmap(26, 26))
        self.newAction.setIcon(icon("new", self.theme.accentText))
        self.editAction.setIcon(icon("edit", self.theme.text))
        self.deleteAction.setIcon(icon("delete", self.theme.text))
        self.refreshAction.setIcon(icon("refresh", self.theme.text))
        self.summaryAction.setIcon(icon("summary", self.theme.accent))

    # Pestañas principales: Inventario y Ajustes.
    def _createCentral(self) -> None:
        self.tabs = QTabWidget()
        self.tabs.addTab(self._createInventoryTab(), tr("Inventario"))
        self.tabs.addTab(self._createSettingsTab(), tr("Ajustes"))
        self.setCentralWidget(self.tabs)

    # Tabla, filtros y paginación del inventario.
    def _createInventoryTab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        layout.setContentsMargins(16, 14, 16, 8)
        layout.setSpacing(12)
        self.overview = Overview()
        layout.addWidget(self.overview)

        filters = QHBoxLayout()
        self.searchInput = QLineEdit()
        self.searchInput.setPlaceholderText(tr("Nombre, categoría o código (Enter)"))
        self.searchInput.setToolTip(tr("Nombre, categoría o código (Enter)"))
        self.searchInput.setClearButtonEnabled(True)
        self.searchInput.returnPressed.connect(self._search)
        filters.addWidget(self.searchInput, 1)

        filters.addWidget(QLabel(tr("Categoría:")))
        self.categoryCombo = QComboBox()
        self.categoryCombo.setMinimumWidth(128)
        self.categoryCombo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.categoryCombo.activated.connect(lambda _index: self._search())
        filters.addWidget(self.categoryCombo)

        filters.addWidget(QLabel(tr("Stock:")))
        self.stockCombo = QComboBox()
        for label, value in (
            (tr("Todos"), None),
            (tr("Stock bajo"), "low"),
            (tr("Sin stock"), "out"),
            (tr("Stock normal"), "ok"),
        ):
            self.stockCombo.addItem(label, value)
        self.stockCombo.activated.connect(lambda _index: self._search())
        filters.addWidget(self.stockCombo)

        filters.addWidget(QLabel(tr("Precio:")))
        self.minPriceSpin = self._createPriceSpin()
        filters.addWidget(self.minPriceSpin)
        filters.addWidget(QLabel("–"))
        self.maxPriceSpin = self._createPriceSpin()
        filters.addWidget(self.maxPriceSpin)

        clearButton = QPushButton(tr("Limpiar filtros"))
        clearButton.clicked.connect(lambda: self._clearFilters())
        filters.addWidget(clearButton)

        # Menú para mostrar u ocultar columnas; cada usuario tiene su elección.
        self.columnsButton = QPushButton(tr("Columnas"))
        columnsMenu = QMenu(self.columnsButton)
        self.columnActions = {}
        for key, title, _width, _sort in columns:
            action = columnsMenu.addAction(tr(title))
            action.setCheckable(True)
            action.setChecked(key in self.visibleColumns)
            action.toggled.connect(
                lambda checked, columnKey=key: self._toggleColumn(columnKey, checked)
            )
            self.columnActions[key] = action
        self.columnsButton.setMenu(columnsMenu)
        filters.addWidget(self.columnsButton)

        layout.addLayout(filters)

        self.model = InventoryModel(self.theme, self)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionsClickable(True)
        header.setSortIndicatorShown(True)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        for index, (_key, _title, width, _sort) in enumerate(columns):
            self.table.setColumnWidth(index, width)
        header.sectionClicked.connect(self._sortByColumn)
        self.table.doubleClicked.connect(lambda _index: self._editProduct())
        layout.addWidget(self.table, 1)

        pagination = QHBoxLayout()
        self.previousButton = QPushButton(tr("◀ Anterior"))
        self.previousButton.clicked.connect(lambda: self._previousPage())
        self.nextButton = QPushButton(tr("Siguiente ▶"))
        self.nextButton.clicked.connect(lambda: self._nextPage())
        self.pageLabel = QLabel("")
        pagination.addWidget(self.pageLabel)
        pagination.addStretch()
        pagination.addWidget(self.previousButton)
        pagination.addWidget(self.nextButton)
        layout.addLayout(pagination)
        return widget

    # Campo de precio con 'Sin límite' cuando vale 0.
    def _createPriceSpin(self) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setDecimals(2)
        spin.setMaximum(1_000_000_000)
        spin.setMinimum(0)
        spin.setPrefix("$ ")
        # Con valor 0 se muestra "Sin límite" y no se aplica el filtro.
        spin.setSpecialValueText(tr("Sin límite"))
        spin.setMaximumWidth(110)
        spin.editingFinished.connect(lambda: self._search())
        return spin

    # Pestaña de temas, idioma, paginación y salida.
    def _createSettingsTab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        appearanceGroup = QGroupBox(tr("Apariencia"))
        appearance = QVBoxLayout(appearanceGroup)
        appearance.addWidget(QLabel(tr("Tema de colores:")))
        self.themeList = QListWidget()
        self.themeList.setIconSize(QSize(48, 20))
        self.themeList.setMaximumWidth(360)
        self.themeList.currentItemChanged.connect(self._onThemeSelected)
        appearance.addWidget(self.themeList)

        # Vista previa con los colores reales del tema elegido.
        self.themePreview = QLabel()
        self.themePreview.setTextFormat(Qt.TextFormat.RichText)
        self.themePreview.setWordWrap(True)
        appearance.addWidget(self.themePreview)

        pageRow = QHBoxLayout()
        pageRow.addWidget(QLabel(tr("Filas por página:")))
        self.pageSizeSpin = QSpinBox()
        self.pageSizeSpin.setRange(10, 500)
        self.pageSizeSpin.setSingleStep(10)
        self.pageSizeSpin.setValue(self.perPage)
        # Se conecta después de fijar el valor para no disparar una recarga.
        self.pageSizeSpin.valueChanged.connect(lambda value: self._changePageSize(value))
        pageRow.addWidget(self.pageSizeSpin)
        pageRow.addStretch()
        appearance.addLayout(pageRow)

        languageRow = QHBoxLayout()
        languageRow.addWidget(QLabel(tr("Idioma:")))
        self.languageCombo = QComboBox()
        for code, name in languages.items():
            self.languageCombo.addItem(name, code)
        languageIndex = self.languageCombo.findData(currentLanguage())
        self.languageCombo.setCurrentIndex(languageIndex if languageIndex >= 0 else 0)
        self.languageCombo.activated.connect(lambda index: self._changeLanguage(index))
        languageRow.addWidget(self.languageCombo)
        languageRow.addStretch()
        if self.db.backend == "sqlite":
            questionButton = QPushButton(tr("Pregunta misteriosa"))
            questionButton.clicked.connect(self._configureQuestion)
            languageRow.addWidget(questionButton)
        appearance.addLayout(languageRow)

        # Tema, idioma, filas y columnas son propios de cada cuenta.
        appearance.addWidget(QLabel(tr("Estos ajustes se guardan en tu cuenta.")))
        layout.addWidget(appearanceGroup)

        exitGroup = QGroupBox(tr("Salida"))
        exitLayout = QVBoxLayout(exitGroup)
        self.confirmExitCheck = QCheckBox(tr("Pedir confirmación antes de salir"))
        self.confirmExitCheck.setChecked(self.confirmExit)
        self.confirmExitCheck.toggled.connect(
            lambda active: self._changeConfirmExit(active)
        )
        exitLayout.addWidget(self.confirmExitCheck)

        self.backupExitCheck = QCheckBox(tr("Hacer un respaldo de la base al salir"))
        self.backupExitCheck.setChecked(self.config.backupOnExit)
        self.backupExitCheck.toggled.connect(
            lambda active: self._changeBackupOnExit(active)
        )
        self.backupExitCheck.setVisible(self.user.isAdmin and self.db.backend == "sqlite")
        exitLayout.addWidget(self.backupExitCheck)

        exitButton = QPushButton(tr("Salir de la aplicación"))
        exitButton.clicked.connect(lambda: self.close())
        exitLayout.addWidget(exitButton, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(exitGroup)

        database = (
            self.config.sqlitePath
            if self.db.backend == "sqlite"
            else self.config.pgDatabase
        )
        layout.addWidget(
            QLabel(
                tr("Stock86 {version}  ·  Backend: {backend}  ·  Base: {database}").format(
                    version=__version__, backend=self.db.backend, database=database
                )
            )
        )
        layout.addStretch()

        # Firma de autoría visible al pie de los ajustes.
        layout.addWidget(
            QLabel(
                tr("Desarrollado por {name} · Estudiante de programación").format(
                    name="Castillo-Eric86"
                )
            )
        )

        self._loadThemeList()
        return widget

    def _configureQuestion(self) -> None:
        """Abre la configuración de recuperación de la cuenta que inició sesión."""
        dialog = QuestionDialog(self.auth, self.user, self)
        dialog.exec()
        dialog.deleteLater()

    # Carga los temas disponibles y deja seleccionado el actual.
    def _loadThemeList(self) -> None:
        self.themeList.blockSignals(True)
        self.themeList.clear()
        for theme in themes.values():
            item = QListWidgetItem(_themeIcon(theme), tr(theme.name))
            item.setData(Qt.ItemDataRole.UserRole, theme.id)
            self.themeList.addItem(item)
            if theme.id == self.theme.id:
                self.themeList.setCurrentItem(item)
        self.themeList.blockSignals(False)
        self._updateThemePreview()

    # Aplica el tema elegido en la lista.
    def _onThemeSelected(self, current: QListWidgetItem | None, _previous=None) -> None:
        if current is None:
            return
        themeId = current.data(Qt.ItemDataRole.UserRole)
        if themeId != self.theme.id:
            self._applyTheme(themeId)

    def _applyTheme(self, themeId: str) -> None:
        # Aplica el tema a toda la app y lo guarda en la cuenta del usuario.
        self.theme = applyTheme(QApplication.instance(), themeId)
        self.model.setTheme(self.theme)
        self._updateIcons()
        self.preferences.set(self.user.id, "theme", self.theme.id)
        self._updateThemePreview()
        self.statusBar().showMessage(
            tr("Tema aplicado: {name}").format(name=tr(self.theme.name)), 3000
        )

    # Muestra los colores del tema con textos de ejemplo.
    def _updateThemePreview(self) -> None:
        theme = self.theme
        self.themePreview.setStyleSheet(
            f"background: {theme.background}; color: {theme.text}; "
            f"border: 1px solid {theme.border}; padding: 10px;"
        )
        self.themePreview.setText(
            f'<span style="color:{theme.text}">{tr("Texto principal")}</span> &nbsp;·&nbsp; '
            f'<span style="color:{theme.textMuted}">{tr("Texto suave")}</span> &nbsp;·&nbsp; '
            f'<span style="background:{theme.accent}; color:{theme.accentText};">&nbsp;{tr("Acento")}&nbsp;</span> &nbsp;·&nbsp; '
            f'<span style="background:{theme.lowStock}; color:{theme.lowStockText};">&nbsp;{tr("Stock bajo")}&nbsp;</span>'
        )

    # Cambia el idioma y recrea la ventana para verlo al instante.
    def _changeLanguage(self, index: int) -> None:
        code = self.languageCombo.itemData(index)
        if not code or code == currentLanguage():
            return
        self.preferences.set(self.user.id, "language", code)
        setLanguage(code)
        self._restartWindow()

    def _restartWindow(self) -> None:
        # Recrea la ventana para aplicar el idioma sin reiniciar la app.
        self._saveColumnWidths()
        window = InventoryWindow(
            self.db,
            self.repository,
            self.auth,
            self.preferences,
            self.user,
            self.config,
        )
        # Mantener viva la ventana nueva cuando retorna este método.
        QApplication.instance().inventoryWindow = window
        window.restoreGeometry(self.saveGeometry())
        window.tabs.setCurrentIndex(self.tabs.currentIndex())
        window.show()
        self._restarting = True
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.close()

    # Actualiza cuántas filas se muestran por página.
    def _changePageSize(self, value: int) -> None:
        self.perPage = value
        self.page = 1
        self.preferences.set(self.user.id, "page_size", value)
        self._loadPage()

    # Guarda si se debe confirmar al salir.
    def _changeConfirmExit(self, active: bool) -> None:
        self.confirmExit = active
        self.preferences.set(self.user.id, "confirm_exit", active)

    # Guarda si se debe respaldar la base al salir.
    def _changeBackupOnExit(self, active: bool) -> None:
        previous = self.config.backupOnExit
        try:
            self.auth.requireAdmin()
            self.config.backupOnExit = active
            self.config.save()
        except (AuthError, OSError, ValueError, configparser.Error):
            self.config.backupOnExit = previous
            self.backupExitCheck.blockSignals(True)
            self.backupExitCheck.setChecked(previous)
            self.backupExitCheck.blockSignals(False)
            QMessageBox.warning(
                self,
                tr("Configuración"),
                tr("No se pudo guardar la configuración de respaldo."),
            )

    # ------------------------------------------------------ preferencias
    # Recupera los filtros de la última sesión del usuario.
    def _restoreFilters(self, saved: dict) -> None:
        self.searchInput.setText(saved.get("search", ""))
        category = saved.get("category")
        if category:
            index = self.categoryCombo.findText(category)
            if index >= 0:
                self.categoryCombo.setCurrentIndex(index)
        stockIndex = self.stockCombo.findData(saved.get("stock_status"))
        self.stockCombo.setCurrentIndex(max(stockIndex, 0))
        self.minPriceSpin.setValue(float(saved.get("min_price") or 0))
        self.maxPriceSpin.setValue(float(saved.get("max_price") or 0))

    # Guarda los filtros para la próxima sesión del usuario.
    def _saveFilters(self) -> None:
        self.preferences.setMany(
            self.user.id,
            {
                "search": self.searchInput.text(),
                "category": self._currentCategory(),
                "stock_status": self.stockCombo.currentData(),
                "min_price": self._minPrice(),
                "max_price": self._maxPrice(),
            },
        )

    # Oculta las columnas que el usuario desactivó.
    def _applyVisibleColumns(self) -> None:
        for index, (key, _title, _width, _sort) in enumerate(columns):
            self.table.setColumnHidden(index, key not in self.visibleColumns)

    # Muestra u oculta una columna y guarda la elección del usuario.
    def _toggleColumn(self, key: str, visible: bool) -> None:
        visibleSet = set(self.visibleColumns)
        if visible:
            visibleSet.add(key)
        else:
            visibleSet.discard(key)
        if not visibleSet:
            QMessageBox.information(
                self, tr("Columnas"), tr("Deja al menos una columna visible.")
            )
            action = self.columnActions[key]
            action.blockSignals(True)
            action.setChecked(True)
            action.blockSignals(False)
            return
        self.visibleColumns = [column[0] for column in columns if column[0] in visibleSet]
        self._applyVisibleColumns()
        self.preferences.set(self.user.id, "visible_columns", self.visibleColumns)

    # Restaura los anchos guardados por el usuario.
    def _applyColumnWidths(self) -> None:
        for index, (key, _title, _width, _sort) in enumerate(columns):
            width = self.columnWidths.get(key)
            if width:
                self.table.setColumnWidth(index, int(width))

    # Guarda los anchos actuales de las columnas.
    def _saveColumnWidths(self) -> None:
        self.preferences.set(
            self.user.id,
            "column_widths",
            {
                key: self.table.columnWidth(index)
                for index, (key, _title, _width, _sort) in enumerate(columns)
            },
        )

    # ------------------------------------------------------------ datos
    def _currentCategory(self) -> str | None:
        # La primera entrada del combo es "Todas": no filtra por categoría.
        if self.categoryCombo.currentIndex() <= 0:
            return None
        return self.categoryCombo.currentText()

    # Precio mínimo del filtro, o None si no se usó.
    def _minPrice(self) -> float | None:
        value = self.minPriceSpin.value()
        return value if value > 0 else None

    # Precio máximo del filtro, o None si no se usó.
    def _maxPrice(self) -> float | None:
        value = self.maxPriceSpin.value()
        return value if value > 0 else None

    # Recarga las categorías del filtro sin perder la elegida.
    def _loadCategories(self) -> None:
        current = self.categoryCombo.currentText()
        self.categoryCombo.blockSignals(True)
        self.categoryCombo.clear()
        self.categoryCombo.addItem(tr("Todas"))
        self.categoryCombo.addItems(self.repository.listCategories())
        index = self.categoryCombo.findText(current)
        self.categoryCombo.setCurrentIndex(index if index >= 0 else 0)
        self.categoryCombo.blockSignals(False)

    def _statistics(self) -> dict[str, float]:
        # Totales cacheados: se consultan a la base solo cuando hacen falta.
        if self._statsCache is None:
            self._statsCache = self.repository.getStatistics()
        return self._statsCache

    def _invalidateStatistics(self) -> None:
        # Marca los totales como viejos después de crear, editar o borrar.
        self._statsCache = None

    def _refresh(self) -> None:
        """Vuelve a consultar los totales, las categorías y la página de productos."""
        self._invalidateStatistics()
        self._loadCategories()
        self._loadPage()

    # Trae la página actual de productos y actualiza la tabla.
    def _loadPage(self) -> None:
        data = self.repository.listProducts(
            search=self.searchInput.text(),
            category=self._currentCategory(),
            page=self.page,
            perPage=self.perPage,
            sortBy=self.sortBy,
            descending=self.descending,
            stockStatus=self.stockCombo.currentData(),
            minPrice=self._minPrice(),
            maxPrice=self._maxPrice(),
        )
        self.totalPages = data.totalPages
        if self.page > self.totalPages:
            self.page = self.totalPages
            return self._loadPage()

        self.model.setRows(data.rows)
        self.pageLabel.setText(
            tr("Página {page} de {total}  ·  {count} productos").format(
                page=self.page, total=self.totalPages, count=data.total
            )
        )
        self.previousButton.setEnabled(self.page > 1)
        self.nextButton.setEnabled(self.page < self.totalPages)

        columnIndex = next(
            (i for i, column in enumerate(columns) if column[3] == self.sortBy), 0
        )
        self.table.horizontalHeader().setSortIndicator(
            columnIndex,
            Qt.SortOrder.DescendingOrder
            if self.descending
            else Qt.SortOrder.AscendingOrder,
        )

        self.overview.refresh(self._statistics())
        self.statusLabel.setText(
            f"   {self.user.username} ({self.user.role})    ·    "
            + ("SQLite" if self.db.backend == "sqlite" else "PostgreSQL")
        )

    # Vuelve a la primera página y aplica los filtros.
    def _search(self) -> None:
        self.page = 1
        self._saveFilters()
        self._loadPage()

    # Borra todos los filtros y recarga la tabla.
    def _clearFilters(self) -> None:
        self.searchInput.clear()
        self.categoryCombo.setCurrentIndex(0)
        self.stockCombo.setCurrentIndex(0)
        self.minPriceSpin.setValue(0)
        self.maxPriceSpin.setValue(0)
        self.page = 1
        self._saveFilters()
        self._loadPage()

    # Ordena por la columna clicada (alterna la dirección).
    def _sortByColumn(self, columnIndex: int) -> None:
        sortKey = columns[columnIndex][3]
        if sortKey == self.sortBy:
            self.descending = not self.descending
        else:
            self.sortBy = sortKey
            self.descending = False
        self.preferences.setMany(
            self.user.id,
            {
                "sort_by": self.sortBy,
                "sort_descending": self.descending,
            },
        )
        self.page = 1
        self._loadPage()

    # Pasa a la página anterior si existe.
    def _previousPage(self) -> None:
        if self.page > 1:
            self.page -= 1
            self._loadPage()

    # Pasa a la página siguiente si existe.
    def _nextPage(self) -> None:
        if self.page < self.totalPages:
            self.page += 1
            self._loadPage()

    # Posición de la fila seleccionada, o None si no hay ninguna.
    def _selectedRow(self) -> int | None:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.information(
                self, tr("Sin selección"), tr("Selecciona un producto de la tabla.")
            )
            return None
        return rows[0].row()

    # --------------------------------------------------------- acciones
    def _newProduct(self) -> None:
        dialog = ProductDialog(categories=self.repository.listCategories(), parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted or dialog.result is None:
            return
        try:
            self.repository.create(dialog.result, self.user.username)
        except DuplicateError as exc:
            QMessageBox.critical(self, tr("Código duplicado"), str(exc))
            return
        self._refresh()

    # Abre el formulario de edición del producto seleccionado.
    def _editProduct(self) -> None:
        index = self._selectedRow()
        if index is None:
            return
        itemId = self.model.idAt(index)
        row = self.repository.getById(itemId)
        if row is None:
            QMessageBox.warning(
                self, tr("No encontrado"), tr("Otro usuario eliminó este producto.")
            )
            self._loadPage()
            return
        product = Product(
            itemId=row["item_id"],
            name=row["name"],
            price=row["price"],
            quantity=row["quantity"],
            category=row["category"],
            minStock=row["min_stock"],
            barcode=row["barcode"],
        )
        dialog = ProductDialog(
            product=product, categories=self.repository.listCategories(), parent=self
        )
        if dialog.exec() != QDialog.DialogCode.Accepted or dialog.result is None:
            return
        try:
            self.repository.update(itemId, dialog.result, self.user.username)
        except (DuplicateError, NotFoundError) as exc:
            QMessageBox.critical(self, tr("No se pudo actualizar"), str(exc))
        self._refresh()

    # Pide confirmación y elimina el producto seleccionado.
    def _deleteProduct(self) -> None:
        index = self._selectedRow()
        if index is None:
            return
        row = self.model.rowData(index)
        itemId = int(row["item_id"])
        answer = QMessageBox.question(
            self,
            tr("Eliminar"),
            "<p>"
            + tr("¿Eliminar el producto {name}?").format(name=escape(repr(row["name"])))
            + "</p>",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.repository.delete(itemId, self.user.username)
        except NotFoundError as exc:
            QMessageBox.warning(self, tr("No encontrado"), str(exc))
        self._refresh()

    # Exporta el inventario filtrado a un CSV (con advertencia previa).
    def _exportCsv(self) -> None:
        if (
            QMessageBox.warning(
                self,
                tr("Exportar inventario"),
                tr(
                    "Se exportarán a CSV los productos que cumplen los filtros actuales.\n¿Continuar?"
                ),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        path, _filter = QFileDialog.getSaveFileName(
            self, tr("Exportar inventario"), "stock86.csv", "CSV (*.csv)"
        )
        if not path:
            return
        try:
            total = exportCsv(
                self.repository,
                path,
                search=self.searchInput.text(),
                category=self._currentCategory(),
                stockStatus=self.stockCombo.currentData(),
                minPrice=self._minPrice(),
                maxPrice=self._maxPrice(),
            )
        except (ValueError, OSError, csv.Error):
            QMessageBox.warning(
                self,
                tr("Exportar inventario"),
                tr(
                    "No se pudo guardar el CSV. Revisa la extensión .csv y los permisos de la carpeta."
                ),
            )
            return
        QMessageBox.information(
            self,
            tr("Exportado"),
            tr("Se exportaron {count} productos.").format(count=total),
        )

    # Importa un CSV de productos (con advertencia previa).
    def _importCsv(self) -> None:
        if (
            QMessageBox.warning(
                self,
                tr("Importar productos"),
                tr(
                    "Los productos del CSV se agregarán como registros nuevos y esta "
                    "acción no se puede deshacer.\n¿Continuar?"
                ),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        path, _filter = QFileDialog.getOpenFileName(
            self, tr("Importar productos desde CSV"), "", "CSV (*.csv);;Todos (*)"
        )
        if not path:
            return
        try:
            imported, errors = importCsv(self.repository, path, self.user.username)
        except (OSError, UnicodeError, csv.Error):
            QMessageBox.warning(
                self,
                tr("Importar productos"),
                tr(
                    "No se pudo leer el CSV. Revisa los permisos, el formato y la codificación UTF-8."
                ),
            )
            return
        except ValueError as exc:
            QMessageBox.warning(self, tr("Importar productos"), str(exc))
            return
        summary = tr("Importados: {count}").format(count=imported)
        if errors:
            summary += (
                "\n"
                + tr("Con error: {count}").format(count=len(errors))
                + "\n\n"
                + "\n".join(errors[:10])
            )
        QMessageBox.information(self, tr("Importación terminada"), summary)
        self._refresh()

    # Copia la base a la carpeta de respaldos.
    def _createBackup(self) -> None:
        try:
            self.auth.requireAdmin()
            target = backupModule.createBackup(self.db, self.config)
        except AuthError as exc:
            QMessageBox.warning(self, tr("No permitido"), str(exc))
            return
        except Exception:
            self._backupFailed()
            return
        if target is None:
            QMessageBox.information(
                self,
                tr("Respaldo"),
                tr(
                    "El respaldo desde la aplicación solo aplica a SQLite.\n"
                    "Para PostgreSQL usa pg_dump en el servidor."
                ),
            )
        else:
            QMessageBox.information(
                self,
                tr("Respaldo"),
                "<p>"
                + tr("Respaldo creado:\n{path}")
                .format(path=escape(str(target)))
                .replace("\n", "<br>")
                + "</p>",
            )

    def _backupFailed(self) -> None:
        """Avisa que falló la copia y sugiere qué revisar en la carpeta de respaldos."""
        QMessageBox.warning(
            self,
            tr("Respaldo"),
            tr(
                "No se pudo crear el respaldo. Revisa el espacio y los permisos de la carpeta."
            ),
        )

    # Abre el resumen con gráfico y productos de stock bajo.
    def _showSummary(self) -> None:
        SummaryDialog(self.repository, theme=self.theme, parent=self).exec()

    # Abre la gestión de usuarios (solo administradores).
    def _manageUsers(self) -> None:
        try:
            UsersDialog(self.auth, self.user, parent=self).exec()
        except AuthError as exc:
            QMessageBox.warning(self, tr("No permitido"), str(exc))

    def closeEvent(self, event) -> None:
        # Confirma la salida (si está activado) y respalda antes de cerrar.
        if self._restarting:
            # Cierre por cambio de idioma.
            event.accept()
            return
        if self.confirmExit:
            answer = QMessageBox.question(
                self,
                tr("Salir"),
                tr("¿Cerrar la aplicación?"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        try:
            self._saveColumnWidths()
        except Exception:
            QMessageBox.warning(
                self, tr("Ajustes"), tr("No se pudo guardar el ancho de las columnas.")
            )
        if self.config.backupOnExit and self.db.backend == "sqlite":
            try:
                backupModule.createBackup(self.db, self.config)
            except Exception:
                self._backupFailed()
        event.accept()
