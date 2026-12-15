"""Genera las capturas del README con Qt y una base temporal de demostración."""

import os
import tempfile
from pathlib import Path
from secrets import token_urlsafe

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QLocale
from PySide6.QtWidgets import QApplication

from inventory.auth import AuthService
from inventory.config import Config
from inventory.db import Database
from inventory.models import Product
from inventory.preferences import PreferencesService
from inventory.repository import InventoryRepository
from inventory.ui.app import InventoryWindow
from inventory.ui.login import LoginDialog
from inventory.ui.product_dialog import ProductDialog
from inventory.ui.recovery import RecoveryDialog
from inventory.ui.summary_dialog import SummaryDialog
from inventory.ui.themes import applyTheme
from inventory.ui.users_dialog import UsersDialog

# Nombre, categoría, precio, unidades y mínimo. Todos los datos son ficticios.
PRODUCTOS = [
    ("Café molido · 250 g", "Infusiones", 6450, 18, 6),
    ("Leche entera · 1 L", "Lácteos", 1420, 4, 8),
    ("Aceite de girasol · 1,5 L", "Almacén", 3950, 24, 10),
    ("Arroz largo fino · 1 kg", "Almacén", 1850, 36, 12),
    ("Agua mineral · 2 L", "Bebidas", 1200, 48, 12),
    ("Yerba mate suave · 1 kg", "Infusiones", 4890, 0, 10),
    ("Pan integral · 500 g", "Panadería", 3250, 14, 5),
    ("Yogur natural · 190 g", "Lácteos", 1180, 29, 8),
    ("Jugo de naranja · 1 L", "Bebidas", 2140, 16, 6),
    ("Detergente limón · 750 ml", "Limpieza", 2520, 3, 5),
    ("Fideos tirabuzón · 500 g", "Almacén", 1400, 32, 8),
    ("Galletitas de avena · 200 g", "Panadería", 1850, 23, 6),
    ("Queso crema · 290 g", "Lácteos", 3150, 12, 5),
    ("Té negro · 50 saquitos", "Infusiones", 2380, 20, 6),
    ("Jabón en polvo · 800 g", "Limpieza", 3790, 15, 5),
    ("Harina 000 · 1 kg", "Almacén", 1100, 6, 8),
    ("Soda · 1,5 L", "Bebidas", 1490, 42, 10),
    ("Manteca · 200 g", "Lácteos", 3150, 13, 5),
]


def main():
    """Genera las capturas con cuentas y productos ficticios en una base temporal."""
    output = Path(__file__).resolve().parents[1] / "docs" / "capturas"
    output.mkdir(parents=True, exist_ok=True)
    QLocale.setDefault(QLocale("es_AR"))
    app = QApplication([])
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)

    def capture(widget, name, width, height):
        """Ajusta la ventana, espera a que Qt la dibuje y guarda la imagen en formato PNG."""
        widget.resize(width, height)
        widget.show()
        app.processEvents()
        if not widget.grab().save(str(output / f"{name}.png")):
            raise OSError(f"No se pudo guardar {name}.png")
        widget.hide()

    with tempfile.TemporaryDirectory() as tmp:
        config = Config(
            sqlitePath=str(Path(tmp) / "demo.db"), backupOnExit=False, confirmExit=False
        )
        db = Database(config)
        db.initialize()
        auth = AuthService(db)
        theme = applyTheme(app, config.theme)
        registration = LoginDialog(auth)
        registration.usernameInput.setText("martina")
        registration.confirmUsernameInput.setText("martina")
        registration.questionCombo.setCurrentIndex(
            registration.questionCombo.findData("word")
        )
        capture(registration, "registro", 570, 400)
        user = auth.registerFirstAdmin(
            "martina", token_urlsafe(6), recovery=("word", token_urlsafe(18))
        )
        for name in ("nicolas", "lucia", "santiago"):
            auth.createUser(name, token_urlsafe(6))
        repo = InventoryRepository(db, user.id, auth)
        products = [
            Product(name, price, quantity, category, minimum, f"8600000{i:06d}")
            for i, (name, category, price, quantity, minimum) in enumerate(PRODUCTOS, 1)
        ]
        repo.createMany(products[::-1], user.username)
        window = InventoryWindow(db, repo, auth, PreferencesService(db), user, config)
        capture(window, "inventario", 1280, 800)
        capture(SummaryDialog(repo, theme), "resumen", 884, 652)
        window._applyTheme("light")
        window.stockCombo.setCurrentIndex(window.stockCombo.findData("low"))
        window._search()
        window.statusBar().clearMessage()
        capture(window, "filtros", 1280, 540)
        auth.setActive(
            next(u.id for u in auth.listUsers() if u.username == "santiago"), False
        )
        capture(ProductDialog(products[0], repo.listCategories()), "producto", 490, 396)
        capture(UsersDialog(auth, user), "usuarios", 850, 430)
        recovery = RecoveryDialog(AuthService(db))
        recovery.userCombo.setCurrentIndex(recovery.userCombo.findData(user.id))
        capture(recovery, "recuperacion", 570, 400)


if __name__ == "__main__":
    main()
