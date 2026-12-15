# Resumen del inventario con gráfico de valor por categoría.

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..i18n import tr
from ..repository import InventoryRepository
from .overview import Overview, money
from .themes import Theme, getTheme


# Gráfico horizontal simple dibujado con QPainter.
class BarChart(QWidget):
    # Gráfico horizontal simple dibujado con QPainter.

    # Guarda los datos y ajusta la altura al número de categorías.
    def __init__(self, data: list[tuple[str, float]], theme: Theme, parent=None):
        super().__init__(parent)
        self.data = data
        self.theme = theme
        height = 10 + 30 * max(len(data), 1)
        self.setMinimumHeight(height)
        self.setMaximumHeight(height)

    # Dibuja las barras y los importes con los colores del tema.
    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.data:
            painter.setPen(QColor(self.theme.textMuted))
            painter.drawText(
                self.rect(), Qt.AlignmentFlag.AlignCenter, tr("Todavía no hay datos")
            )
            return

        leftMargin, rightMargin = 130, 128
        rowHeight = 30
        maximum = max(value for _, value in self.data) or 1
        available = max(self.width() - leftMargin - rightMargin, 10)

        for index, (category, value) in enumerate(self.data):
            y = index * rowHeight + 5
            painter.setPen(QColor(self.theme.text))
            painter.drawText(
                0,
                y,
                leftMargin - 10,
                rowHeight,
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                self.fontMetrics().elidedText(
                    category, Qt.TextElideMode.ElideRight, leftMargin - 16
                ),
            )
            width = int(available * value / maximum)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(self.theme.surfaceAlt))
            painter.drawRoundedRect(leftMargin, y + 8, available, 14, 4, 4)
            painter.setBrush(QColor(self.theme.accent))
            painter.drawRoundedRect(leftMargin, y + 8, width, 14, 4, 4)
            painter.setPen(QColor(self.theme.text))
            painter.drawText(
                leftMargin + available,
                y,
                rightMargin,
                rowHeight,
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                money(value),
            )


# Totales, valor por categoría y productos con stock bajo.
class SummaryDialog(QDialog):
    # Totales, valor por categoría y productos con stock bajo.

    # Trae los totales y arma tarjetas, gráfico y tabla.
    def __init__(
        self, repository: InventoryRepository, theme: Theme | None = None, parent=None
    ):
        super().__init__(parent)
        self.theme = theme or getTheme("dark")
        self.setWindowTitle(tr("Resumen del inventario"))
        self.setMinimumSize(760, 620)

        statistics = repository.getStatistics()
        byCategory = repository.getValueByCategory()
        page = repository.listProducts(
            onlyLowStock=True, perPage=100, sortBy="quantity", descending=False
        )
        title = QLabel(self.windowTitle())
        title.setObjectName("title")
        self.overview = Overview()
        self.overview.refresh(statistics)

        chartLabel = QLabel(
            tr("Valor por categoría")
            if len(byCategory) <= 12
            else tr("Valor por categoría · 12 principales")
        )
        chartLabel.setStyleSheet("font-weight: 600; margin-top: 8px;")
        chart = BarChart(byCategory[:12], self.theme)

        heading = tr("Productos para reponer")
        if page.total > len(page.rows):
            heading += tr(" · {count} de {total}").format(
                count=len(page.rows), total=page.total
            )
        stockLabel = QLabel(heading)
        stockLabel.setStyleSheet("font-weight: 600; margin-top: 8px;")
        table = QTableWidget(len(page.rows), 3)
        table.setShowGrid(False)
        table.setAlternatingRowColors(True)
        table.setColumnWidth(1, 120)
        table.setColumnWidth(2, 135)
        table.horizontalHeader().setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        table.setHorizontalHeaderLabels(
            [tr("Producto"), tr("Cantidad"), tr("Stock mínimo")]
        )
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for row, product in enumerate(page.rows):
            table.setItem(row, 0, QTableWidgetItem(product["name"]))
            quantity = QTableWidgetItem(str(product["quantity"]))
            quantity.setForeground(
                QColor(self.theme.warning if product["quantity"] else self.theme.empty)
            )
            table.setItem(row, 1, quantity)
            table.setItem(row, 2, QTableWidgetItem(str(product["min_stock"])))

        closeButton = QPushButton(tr("Cerrar"))
        closeButton.clicked.connect(lambda: self.accept())

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(self.overview)
        layout.addWidget(chartLabel)
        layout.addWidget(chart)
        layout.addWidget(stockLabel)
        layout.addWidget(table, 1)
        layout.addWidget(closeButton, alignment=Qt.AlignmentFlag.AlignRight)
