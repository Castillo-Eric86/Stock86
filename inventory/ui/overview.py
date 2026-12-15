"""Indicadores compartidos por el inventario y el resumen."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..i18n import currentLanguage, tr


def money(value: float) -> str:
    """Da formato al importe con los separadores del idioma elegido."""
    amount = f"{value:,.2f}"
    if currentLanguage() == "es":
        amount = amount.translate(str.maketrans(",.", ".,"))
    return f"$ {amount}"


class Overview(QWidget):
    """Muestra los indicadores generales del inventario de la cuenta."""
    def __init__(self):
        """Prepara una tarjeta para cada total y resalta los estados de stock."""
        super().__init__()
        self.values = {}
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        for key, title in (
            ("products", "Productos"),
            ("units", "Unidades"),
            ("low", "Stock bajo"),
            ("out", "Sin stock"),
            ("value", "Valor total"),
        ):
            card = QFrame()
            card.setObjectName("metric")
            layout = QVBoxLayout(card)
            layout.setContentsMargins(14, 9, 14, 9)
            layout.setSpacing(2)
            label = QLabel(tr(title))
            label.setObjectName("caption")
            layout.addWidget(label)
            value = QLabel()
            value.setObjectName("amount")
            value.setProperty("metric", key)
            value.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(value)
            self.values[key] = value
            row.addWidget(card, 3 if key == "value" else 2)

    def refresh(self, stats):
        """Actualiza los valores sin volver a crear las tarjetas."""
        for key, label in self.values.items():
            label.setText(money(stats[key]) if key == "value" else str(stats[key]))
