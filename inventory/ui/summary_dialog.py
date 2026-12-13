# Resumen del inventario con gráfico de valor por categoría.

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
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
from .themes import Theme, getTheme


# Gráfico horizontal simple dibujado con QPainter.
class BarChart(QWidget):
    # Gráfico horizontal simple dibujado con QPainter.

    # Guarda los datos y ajusta la altura al número de categorías.
    def __init__(self, data: list[tuple[str, float]], theme: Theme, parent=None):
        super().__init__(parent)
        self.data = data
        self.theme = theme
        height = 30 + 30 * max(len(data), 1)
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

        leftMargin, rightMargin = 130, 120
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
                category,
            )
            width = max(int(available * value / maximum), 2)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(self.theme.accent))
            painter.drawRoundedRect(leftMargin, y + 5, width, rowHeight - 10, 2, 2)
            painter.setPen(QColor(self.theme.text))
            painter.drawText(
                leftMargin + width + 8,
                y,
                rightMargin,
                rowHeight,
                Qt.AlignmentFlag.AlignVCenter,
                f"${value:,.2f}",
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
        lowStock = repository.listProducts(onlyLowStock=True, perPage=100).rows

        title = QLabel(tr("Resumen del inventario"))
        title.setStyleSheet("font-size: 20px; font-weight: 700;")

        cards = QHBoxLayout()
        for label, value in (
            (tr("Productos"), str(statistics["products"])),
            (tr("Unidades"), str(statistics["units"])),
            (tr("Valor total"), f"${statistics['value']:,.2f}"),
            (tr("Stock bajo"), str(len(lowStock))),
        ):
            card = QLabel(f"<b>{value}</b><br>{label}")
            card.setAlignment(Qt.AlignmentFlag.AlignCenter)
            card.setStyleSheet(
                f"background: {self.theme.surface}; color: {self.theme.text}; "
                f"border: 1px solid {self.theme.border}; border-radius: 2px; padding: 12px;"
            )
            cards.addWidget(card)

        chartLabel = QLabel(tr("Valor por categoría"))
        chartLabel.setStyleSheet("font-weight: 600; margin-top: 8px;")
        chart = BarChart(byCategory[:12], self.theme)

        stockLabel = QLabel(tr("Productos con stock bajo"))
        stockLabel.setStyleSheet("font-weight: 600; margin-top: 8px;")
        table = QTableWidget(len(lowStock), 3)
        table.setHorizontalHeaderLabels(
            [tr("Producto"), tr("Cantidad"), tr("Stock mínimo")]
        )
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for row, product in enumerate(lowStock):
            table.setItem(row, 0, QTableWidgetItem(product["name"]))
            table.setItem(row, 1, QTableWidgetItem(str(product["quantity"])))
            table.setItem(row, 2, QTableWidgetItem(str(product["min_stock"])))

        closeButton = QPushButton(tr("Cerrar"))
        closeButton.clicked.connect(lambda: self.accept())

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addLayout(cards)
        layout.addWidget(chartLabel)
        layout.addWidget(chart)
        layout.addWidget(stockLabel)
        layout.addWidget(table, 1)
        layout.addWidget(closeButton, alignment=Qt.AlignmentFlag.AlignRight)
