# Diálogo de inicio de sesión.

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

from ..auth import AuthService
from ..i18n import tr
from ..models import User


# Pide usuario y contraseña antes de abrir la ventana principal.
class LoginDialog(QDialog):
    # Pide usuario y contraseña antes de abrir la ventana principal.

    # Arma el formulario de usuario y contraseña.
    def __init__(self, auth: AuthService, parent=None):
        super().__init__(parent)
        self.auth = auth
        self.user: User | None = None
        self.setWindowTitle(f"{tr('Iniciar sesión')} - Stock86")
        self.setModal(True)
        self.setMinimumWidth(380)

        title = QLabel("Stock86")
        title.setStyleSheet("font-size: 22px; font-weight: 700;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle = QLabel(tr("Inventario del almacén"))
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.usernameInput = QLineEdit()
        self.usernameInput.setPlaceholderText(tr("Usuario"))
        self.passwordInput = QLineEdit()
        self.passwordInput.setPlaceholderText(tr("Contraseña"))
        self.passwordInput.setEchoMode(QLineEdit.EchoMode.Password)

        form = QFormLayout()
        form.addRow(tr("Usuario"), self.usernameInput)
        form.addRow(tr("Contraseña"), self.passwordInput)

        self.loginButton = QPushButton(tr("Entrar"))
        self.loginButton.setObjectName("primary")
        self.loginButton.setDefault(True)
        self.loginButton.clicked.connect(lambda: self._tryLogin())
        cancelButton = QPushButton(tr("Cancelar"))
        cancelButton.clicked.connect(lambda: self.reject())

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(cancelButton)
        buttons.addWidget(self.loginButton)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(10)
        layout.addLayout(form)
        layout.addSpacing(10)
        layout.addLayout(buttons)

        self.passwordInput.returnPressed.connect(lambda: self._tryLogin())
        self.usernameInput.setFocus()

    # Valida los campos y autentica contra la base.
    def _tryLogin(self) -> None:
        username = self.usernameInput.text().strip()
        password = self.passwordInput.text()
        if not username or not password:
            QMessageBox.warning(
                self, tr("Faltan datos"), tr("Escribe tu usuario y contraseña.")
            )
            return
        authenticated = self.auth.authenticate(username, password)
        if authenticated is None:
            QMessageBox.critical(
                self,
                tr("Acceso denegado"),
                tr("Usuario o contraseña incorrectos, o la cuenta está desactivada."),
            )
            self.passwordInput.clear()
            self.passwordInput.setFocus()
            return
        self.user = authenticated
        self.accept()
