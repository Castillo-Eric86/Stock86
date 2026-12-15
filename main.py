# Punto de entrada de la aplicación de inventario.

from __future__ import annotations

import sqlite3
import sys

from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

from inventory.auth import AuthService, SessionExpired
from inventory.config import Config
from inventory.db import Database
from inventory.i18n import setLanguage, tr
from inventory.preferences import PreferencesService
from inventory.repository import InventoryRepository
from inventory.ui.app import InventoryWindow
from inventory.ui.login import LoginDialog
from inventory.ui.themes import applyTheme


def _handleUiError(errorType, error, traceback):
    # Qt envía aquí las excepciones de los botones y los atajos.
    if isinstance(error, SessionExpired):
        QMessageBox.warning(None, tr("Acceso denegado"), str(error))
        QApplication.exit(1)
    elif isinstance(error, sqlite3.Error) or errorType.__module__.startswith("psycopg"):
        QMessageBox.critical(
            None,
            tr("Error"),
            tr("No se pudo completar la operación. Revisa la conexión a la base de datos."),
        )
    else:
        sys.__excepthook__(errorType, error, traceback)


# Arranca la base, pide login (o registro inicial) y abre la ventana principal.
def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Stock86")
    app.setStyle("Fusion")
    sys.excepthook = _handleUiError

    try:
        config = Config.load()
        setLanguage(config.language)
        applyTheme(app, config.theme)

        db = Database(config)
        db.initialize()
        auth = AuthService(db)
        preferences = PreferencesService(db)

        login = LoginDialog(auth)
        if login.exec() != QDialog.DialogCode.Accepted or login.user is None:
            return 0
        user = login.user

        # Cada usuario recupera su idioma y su tema guardados al iniciar sesión.
        setLanguage(preferences.get(user.id, "language", config.language))
        applyTheme(app, preferences.get(user.id, "theme", config.theme))

        repository = InventoryRepository(db, user.id, auth)
        window = InventoryWindow(db, repository, auth, preferences, user, config)
        window.showMaximized()
    except Exception as exc:
        QMessageBox.critical(
            None,
            tr("Error"),
            tr(
                "No se pudo iniciar Stock86. Revisa config.ini y el acceso a la base de datos. ({error})"
            ).format(error=type(exc).__name__),
        )
        return 1

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
