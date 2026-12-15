"""Registro de operadores y alta de cuentas a cargo de un administrador."""

from PySide6.QtWidgets import QComboBox, QMessageBox

from ..auth import AuthError, AuthService
from ..i18n import tr
from ..models import User
from .account_form import AccountDialog


class RegisterDialog(AccountDialog):
    """Comparte las validaciones entre el registro abierto y la gestión de cuentas."""

    def __init__(self, auth: AuthService, parent=None, *, managed: bool = False):
        """Permite elegir el rol solo en el formulario de administración."""
        note = (
            tr("Elegí el rol de la cuenta nueva.")
            if managed
            else tr("La cuenta nueva tendrá el rol de operador.")
        )
        if auth.db.backend == "sqlite":
            note += " " + tr(
                "La pregunta es opcional y permite recuperar el acceso en esta PC."
            )
        super().__init__(auth, tr("Crear cuenta"), note, tr("Crear cuenta"), parent)
        self.user: User | None = None
        self.addRegistration()
        self.roleCombo = None
        if managed:
            self.roleCombo = QComboBox()
            self.roleCombo.addItems(["operador", "admin"])
            self.form.addRow(tr("Rol"), self.roleCombo)
        self.submit.clicked.connect(self._register)
        self.usernameInput.setFocus()

    def _register(self) -> None:
        """Crea la cuenta y conserva la sesión actual si el alta es administrativa."""
        try:
            username, password, recovery = self.registrationData()
            if self.roleCombo is None:
                self.user = self.auth.register(username, password, recovery=recovery)
            else:
                self.auth.createUser(
                    username, password, self.roleCombo.currentText(), recovery=recovery
                )
        except AuthError as exc:
            QMessageBox.warning(self, tr("No se pudo crear la cuenta"), str(exc))
            return
        self.accept()
