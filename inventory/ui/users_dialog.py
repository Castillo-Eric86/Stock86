# Gestión de usuarios (solo administradores).

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..auth import AuthError, AuthService, DuplicateUserError
from ..i18n import tr
from ..models import User


# Lista las cuentas y permite crear, activar/desactivar y cambiar claves.
class UsersDialog(QDialog):
    # Lista las cuentas y permite crear, activar/desactivar y cambiar claves.

    # Arma la tabla, el formulario y los botones de gestión.
    def __init__(self, auth: AuthService, currentUser: User, parent=None):
        super().__init__(parent)
        self.auth = auth
        self.currentUser = currentUser
        self.setWindowTitle(tr("Gestión de usuarios"))
        self.setModal(True)
        self.setMinimumSize(720, 460)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            ["ID", tr("Usuario"), tr("Rol"), tr("Activo")]
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        form = QHBoxLayout()
        form.addWidget(QLabel(tr("Usuario:")))
        self.usernameInput = QLineEdit()
        self.usernameInput.setMaximumWidth(160)
        form.addWidget(self.usernameInput)

        form.addWidget(QLabel(tr("Contraseña:")))
        self.passwordInput = QLineEdit()
        self.passwordInput.setEchoMode(QLineEdit.EchoMode.Password)
        self.passwordInput.setMaximumWidth(160)
        form.addWidget(self.passwordInput)

        form.addWidget(QLabel(tr("Rol:")))
        self.roleCombo = QComboBox()
        self.roleCombo.addItems(["operador", "admin"])
        form.addWidget(self.roleCombo)

        createButton = QPushButton(tr("Crear"))
        createButton.clicked.connect(lambda: self._createUser())
        form.addWidget(createButton)
        form.addStretch()

        buttons = QHBoxLayout()
        toggleButton = QPushButton(tr("Activar / desactivar"))
        toggleButton.clicked.connect(lambda: self._toggleActive())
        buttons.addWidget(toggleButton)
        passwordButton = QPushButton(tr("Cambiar contraseña"))
        passwordButton.clicked.connect(lambda: self._changePassword())
        buttons.addWidget(passwordButton)
        roleButton = QPushButton(tr("Cambiar rol"))
        roleButton.clicked.connect(lambda: self._changeRole())
        buttons.addWidget(roleButton)
        buttons.addStretch()
        closeButton = QPushButton(tr("Cerrar"))
        closeButton.clicked.connect(lambda: self.accept())
        buttons.addWidget(closeButton)

        note = QLabel(
            tr("Cada usuario tiene su propio inventario y sus preferencias.")
        )
        note.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addWidget(note)
        layout.addWidget(self.table)
        layout.addLayout(form)
        layout.addLayout(buttons)

        self._reload()

    # Vuelve a leer los usuarios y refresca la tabla.
    def _reload(self) -> None:
        users = self.auth.listUsers()
        self.table.setRowCount(len(users))
        for row, user in enumerate(users):
            self.table.setItem(row, 0, QTableWidgetItem(str(user.id)))
            self.table.setItem(row, 1, QTableWidgetItem(user.username))
            self.table.setItem(row, 2, QTableWidgetItem(user.role))
            self.table.setItem(
                row, 3, QTableWidgetItem(tr("Sí") if user.active else tr("No"))
            )

    # Usuario seleccionado en la tabla, o None.
    def _selectedUser(self) -> User | None:
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(
                self, tr("Sin selección"), tr("Selecciona un usuario de la lista.")
            )
            return None
        return User(
            id=int(self.table.item(row, 0).text()),
            username=self.table.item(row, 1).text(),
            role=self.table.item(row, 2).text(),
            active=self.table.item(row, 3).text() == tr("Sí"),
        )

    # Valida y crea una cuenta nueva.
    def _createUser(self) -> None:
        try:
            self.auth.createUser(
                self.usernameInput.text(),
                self.passwordInput.text(),
                self.roleCombo.currentText(),
            )
        except (AuthError, DuplicateUserError) as exc:
            QMessageBox.critical(self, tr("No se pudo crear"), str(exc))
            return
        self.usernameInput.clear()
        self.passwordInput.clear()
        self._reload()

    # Activa o desactiva la cuenta seleccionada.
    def _toggleActive(self) -> None:
        user = self._selectedUser()
        if user is None:
            return
        if user.id == self.currentUser.id:
            QMessageBox.warning(
                self, tr("No permitido"), tr("No puedes desactivar tu propio usuario.")
            )
            return
        self.auth.setActive(user.id, not user.active)
        self._reload()

    # Pide y guarda una nueva contraseña para el usuario elegido.
    def _changePassword(self) -> None:
        user = self._selectedUser()
        if user is None:
            return
        newPassword, accepted = QInputDialog.getText(
            self,
            tr("Cambiar contraseña"),
            tr("Nueva contraseña para {user}:").format(user=user.username),
            QLineEdit.EchoMode.Password,
        )
        if not accepted or not newPassword:
            return
        try:
            self.auth.changePassword(user.username, newPassword)
        except AuthError as exc:
            QMessageBox.critical(self, tr("No se pudo cambiar"), str(exc))
            return
        QMessageBox.information(self, tr("Listo"), tr("Contraseña actualizada."))

    # Pide y guarda un nuevo rol para el usuario elegido.
    def _changeRole(self) -> None:
        user = self._selectedUser()
        if user is None:
            return
        if user.id == self.currentUser.id:
            QMessageBox.warning(
                self, tr("No permitido"), tr("No puedes cambiar tu propio rol.")
            )
            return
        roles = ["operador", "admin"]
        role, accepted = QInputDialog.getItem(
            self,
            tr("Cambiar rol"),
            tr("Nuevo rol para {user}:").format(user=user.username),
            roles,
            roles.index(user.role) if user.role in roles else 0,
            False,
        )
        if not accepted or role == user.role:
            return
        try:
            self.auth.changeRole(user.id, role)
        except AuthError as exc:
            QMessageBox.critical(self, tr("No se pudo cambiar"), str(exc))
            return
        QMessageBox.information(self, tr("Listo"), tr("Rol actualizado."))
        self._reload()
