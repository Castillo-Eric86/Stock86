# Diálogo para crear o editar un producto.

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QVBoxLayout,
)

from ..i18n import tr
from ..models import Product


# Formulario de alta o edición. El producto aceptado queda en `result`.
class ProductDialog(QDialog):
    # Formulario de alta o edición. El producto aceptado queda en ``result``.

    # Completa el formulario con el producto (o valores por defecto).
    def __init__(
        self,
        product: Product | None = None,
        categories: list[str] | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.product = product
        self.result: Product | None = None
        self.setWindowTitle(tr("Editar producto") if product else tr("Nuevo producto"))
        self.setModal(True)
        self.setMinimumWidth(420)

        self.nameInput = QLineEdit(product.name if product else "")
        self.categoryCombo = QComboBox()
        self.categoryCombo.setEditable(True)
        self.categoryCombo.addItems(categories or [])
        self.categoryCombo.setCurrentText(product.category if product else "General")

        self.priceSpin = QDoubleSpinBox()
        self.priceSpin.setDecimals(2)
        self.priceSpin.setGroupSeparatorShown(True)
        self.priceSpin.setMaximum(1_000_000_000)
        self.priceSpin.setPrefix("$ ")
        if product:
            self.priceSpin.setValue(product.price)

        self.quantitySpin = QSpinBox()
        self.quantitySpin.setMaximum(1_000_000_000)
        if product:
            self.quantitySpin.setValue(product.quantity)

        self.minStockSpin = QSpinBox()
        self.minStockSpin.setMaximum(1_000_000_000)
        self.minStockSpin.setValue(product.minStock if product else 5)

        self.barcodeInput = QLineEdit((product.barcode or "") if product else "")

        form = QFormLayout()
        form.setVerticalSpacing(10)
        form.setHorizontalSpacing(20)
        form.addRow(tr("Nombre *"), self.nameInput)
        form.addRow(tr("Categoría"), self.categoryCombo)
        form.addRow(tr("Precio *"), self.priceSpin)
        form.addRow(tr("Cantidad *"), self.quantitySpin)
        form.addRow(tr("Stock mínimo"), self.minStockSpin)
        form.addRow(tr("Código de barras"), self.barcodeInput)

        buttons = QDialogButtonBox()
        save = buttons.addButton(tr("Guardar"), QDialogButtonBox.ButtonRole.AcceptRole)
        save.setObjectName("primary")
        buttons.addButton(tr("Cancelar"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(16)
        title = QLabel(self.windowTitle())
        title.setObjectName("title")
        layout.addWidget(title)
        layout.addLayout(form)
        layout.addWidget(buttons)
        self.nameInput.setFocus()

    # Valida los datos y arma el producto que devuelve el diálogo.
    def _save(self) -> None:
        name = self.nameInput.text().strip()
        if not name:
            QMessageBox.warning(self, tr("Faltan datos"), tr("El nombre es obligatorio."))
            self.nameInput.setFocus()
            return
        self.result = Product(
            itemId=self.product.itemId if self.product else None,
            name=name,
            price=self.priceSpin.value(),
            quantity=self.quantitySpin.value(),
            category=self.categoryCombo.currentText().strip() or "General",
            minStock=self.minStockSpin.value(),
            barcode=self.barcodeInput.text().strip() or None,
        )
        self.accept()
