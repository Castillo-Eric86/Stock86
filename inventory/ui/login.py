"""Ingreso a Stock86 y registro del primer administrador."""

from PySide6.QtWidgets import QDialog, QLineEdit, QMessageBox, QPushButton

from ..auth import AuthError, AuthService
from ..i18n import tr
from ..models import User
from .account_form import AccountDialog, secretInput
from .recovery import RecoveryDialog
from .register import RegisterDialog


class LoginDialog(AccountDialog):
    """Presenta el registro inicial o el ingreso habitual según la base elegida."""

    def __init__(self, auth: AuthService, parent=None):
        """Separa los campos del registro de los que se usan para iniciar sesión."""
        first = not auth.hasUsers()
        note = (
            tr("Creá la cuenta de administrador para empezar.")
            if first
            else tr("Iniciar sesión")
        )
        if first and auth.db.backend == "sqlite":
            note += " " + tr(
                "La pregunta es opcional y permite recuperar el acceso en esta PC."
            )
        action = tr("Crear administrador") if first else tr("Entrar")
        super().__init__(auth, "Stock86", note, action, parent)
        self.setWindowTitle(f"{action} - Stock86")
        self.firstRun = first
        self.user: User | None = None
        if first:
            self.addRegistration()
        else:
            self.usernameInput = QLineEdit()
            self.passwordInput = secretInput()
            self.form.addRow(tr("Usuario"), self.usernameInput)
            self.form.addRow(tr("Contraseña"), self.passwordInput)
            if auth.db.backend == "sqlite":
                recover = QPushButton(tr("Olvidé mi contraseña"))
                recover.clicked.connect(self._openRecovery)
                self.buttons.insertWidget(0, recover)
            if auth.db.config.allowRegistration:
                register = QPushButton(tr("Crear cuenta"))
                register.clicked.connect(self._openRegister)
                self.buttons.insertWidget(0, register)
        self.submit.clicked.connect(self._tryLogin)
        self.usernameInput.setFocus()

    def _tryLogin(self) -> None:
        """Valida el registro inicial o comprueba la contraseña de una cuenta existente."""
        if self.firstRun:
            try:
                username, password, recovery = self.registrationData()
                self.user = self.auth.registerFirstAdmin(
                    username, password, recovery=recovery
                )
            except AuthError as exc:
                QMessageBox.warning(self, tr("No se pudo crear la cuenta"), str(exc))
                return
        else:
            username = self.usernameInput.text().strip()
            password = self.passwordInput.text()
            if not username or not password:
                QMessageBox.warning(
                    self, tr("Faltan datos"), tr("Escribí tu usuario y contraseña.")
                )
                return
            self.user = self.auth.authenticate(username, password)
            if self.user is None:
                QMessageBox.critical(
                    self,
                    tr("Acceso denegado"),
                    tr("Usuario o contraseña incorrectos, o la cuenta está desactivada."),
                )
                self.passwordInput.clear()
                self.passwordInput.setFocus()
                return
        self.passwordInput.clear()
        if self.firstRun:
            self.confirmInput.clear()
            if self.auth.db.backend == "sqlite":
                self.answerInput.clear()
        self.accept()

    def _openRegister(self) -> None:
        """Abre el registro opcional e inicia sesión con la cuenta creada."""
        dialog = RegisterDialog(self.auth, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.user is not None:
            self.user = dialog.user
            self.accept()
        dialog.deleteLater()

    def _openRecovery(self) -> None:
        """Vuelve al ingreso con el usuario elegido y la contraseña en blanco."""
        self.passwordInput.clear()
        dialog = RecoveryDialog(self.auth, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.usernameInput.setText(dialog.userCombo.currentText())
            self.passwordInput.setFocus()
        dialog.deleteLater()
