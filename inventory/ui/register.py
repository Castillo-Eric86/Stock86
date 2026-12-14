# Diálogo para crear una cuenta nueva desde el inicio de sesión.

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from ..auth import AuthError, AuthService, DuplicateUserError
from ..i18n import tr
from ..models import User


# Pide usuario y contraseña para registrarse como operador.
class RegisterDialog(QDialog):
    # Pide usuario y contraseña para registrarse como operador.

    # Arma el formulario de registro.
    def __init__(self, auth: AuthService, parent=None):
        super().__init__(parent)
        self.auth = auth
        self.user: User | None = None
        self.setWindowTitle(f"{tr('Crear cuenta')} - Stock86")
        self.setModal(True)
        self.setMinimumWidth(380)

        title = QLabel(tr("Crear cuenta"))
        title.setStyleSheet("font-size: 20px; font-weight: 700;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle = QLabel(
            tr(
                "Las cuentas nuevas entran como operador; un administrador "
                "puede cambiar el rol después."
            )
        )
        subtitle.setWordWrap(True)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.usernameInput = QLineEdit()
        self.usernameInput.setPlaceholderText(tr("Usuario"))
        self.passwordInput = QLineEdit()
        self.passwordInput.setPlaceholderText(tr("Contraseña"))
        self.passwordInput.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirmInput = QLineEdit()
        self.confirmInput.setPlaceholderText(tr("Repetir contraseña"))
        self.confirmInput.setEchoMode(QLineEdit.EchoMode.Password)

        form = QFormLayout()
        form.addRow(tr("Usuario"), self.usernameInput)
        form.addRow(tr("Contraseña"), self.passwordInput)
        form.addRow(tr("Repetir contraseña"), self.confirmInput)

        self.createButton = QPushButton(tr("Crear cuenta"))
        self.createButton.setObjectName("primary")
        self.createButton.setDefault(True)
        self.createButton.clicked.connect(lambda: self._register())
        cancelButton = QPushButton(tr("Cancelar"))
        cancelButton.clicked.connect(lambda: self.reject())

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(cancelButton)
        buttons.addWidget(self.createButton)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(10)
        layout.addLayout(form)
        layout.addSpacing(10)
        layout.addLayout(buttons)

        self.confirmInput.returnPressed.connect(lambda: self._register())
        self.usernameInput.setFocus()

    # Valida los datos y crea la cuenta.
    def _register(self) -> None:
        username = self.usernameInput.text().strip()
        password = self.passwordInput.text()
        if not username or not password:
            QMessageBox.warning(
                self, tr("Faltan datos"), tr("Escribe tu usuario y contraseña.")
            )
            return
        if password != self.confirmInput.text():
            QMessageBox.warning(
                self, tr("Faltan datos"), tr("Las contraseñas no coinciden.")
            )
            self.confirmInput.clear()
            self.confirmInput.setFocus()
            return
        try:
            self.user = self.auth.register(username, password)
        except (AuthError, DuplicateUserError) as exc:
            QMessageBox.critical(self, tr("No se pudo crear la cuenta"), str(exc))
            return
        self.accept()
