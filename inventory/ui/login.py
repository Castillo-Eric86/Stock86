# Diálogo de inicio de sesión y registro inicial del administrador.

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
from .register import RegisterDialog


# Pide usuario y contraseña antes de abrir la ventana principal.
class LoginDialog(QDialog):
    # Pide usuario y contraseña, o registra al primer administrador.

    # Arma el formulario según haya cuentas o sea el primer inicio.
    def __init__(self, auth: AuthService, parent=None):
        super().__init__(parent)
        self.auth = auth
        self.user: User | None = None
        # Sin cuentas todavía: se registra el primer administrador.
        self.firstRun = not auth.hasUsers()
        self.setWindowTitle(
            f"{tr('Crear administrador') if self.firstRun else tr('Iniciar sesión')}"
            " - Stock86"
        )
        self.setModal(True)
        self.setMinimumWidth(380)

        title = QLabel("Stock86")
        title.setStyleSheet("font-size: 22px; font-weight: 700;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle = QLabel(
            tr("Crea la cuenta de administrador para empezar.")
            if self.firstRun
            else tr("Inventario del almacén")
        )
        subtitle.setWordWrap(True)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.usernameInput = QLineEdit()
        self.usernameInput.setPlaceholderText(tr("Usuario"))
        self.passwordInput = QLineEdit()
        self.passwordInput.setPlaceholderText(tr("Contraseña"))
        self.passwordInput.setEchoMode(QLineEdit.EchoMode.Password)

        form = QFormLayout()
        form.addRow(tr("Usuario"), self.usernameInput)
        form.addRow(tr("Contraseña"), self.passwordInput)

        self.confirmInput: QLineEdit | None = None
        if self.firstRun:
            self.confirmInput = QLineEdit()
            self.confirmInput.setPlaceholderText(tr("Repetir contraseña"))
            self.confirmInput.setEchoMode(QLineEdit.EchoMode.Password)
            form.addRow(tr("Repetir contraseña"), self.confirmInput)

        self.loginButton = QPushButton(
            tr("Crear administrador") if self.firstRun else tr("Entrar")
        )
        self.loginButton.setObjectName("primary")
        self.loginButton.setDefault(True)
        self.loginButton.clicked.connect(lambda: self._tryLogin())
        cancelButton = QPushButton(tr("Cancelar"))
        cancelButton.clicked.connect(lambda: self.reject())

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(cancelButton)
        if not self.firstRun:
            registerButton = QPushButton(tr("Crear cuenta"))
            registerButton.clicked.connect(lambda: self._openRegister())
            buttons.addWidget(registerButton)
        buttons.addWidget(self.loginButton)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(10)
        layout.addLayout(form)
        layout.addSpacing(10)
        layout.addLayout(buttons)

        self.passwordInput.returnPressed.connect(lambda: self._tryLogin())
        if self.confirmInput is not None:
            self.confirmInput.returnPressed.connect(lambda: self._tryLogin())
        self.usernameInput.setFocus()

    # Valida los campos y autentica (o registra al primer admin).
    def _tryLogin(self) -> None:
        username = self.usernameInput.text().strip()
        password = self.passwordInput.text()
        if not username or not password:
            QMessageBox.warning(
                self, tr("Faltan datos"), tr("Escribe tu usuario y contraseña.")
            )
            return

        if self.firstRun:
            if self.confirmInput is None or password != self.confirmInput.text():
                QMessageBox.warning(
                    self, tr("Faltan datos"), tr("Las contraseñas no coinciden.")
                )
                if self.confirmInput is not None:
                    self.confirmInput.clear()
                    self.confirmInput.setFocus()
                return
            try:
                self.user = self.auth.registerFirstAdmin(username, password)
            except (AuthError, DuplicateUserError) as exc:
                QMessageBox.critical(self, tr("No se pudo crear"), str(exc))
                return
            self.accept()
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

    # Abre el registro de una cuenta nueva y entra directo si se creó.
    def _openRegister(self) -> None:
        dialog = RegisterDialog(self.auth, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.user is not None:
            self.user = dialog.user
            self.accept()
