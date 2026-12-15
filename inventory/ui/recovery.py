"""Configuración de la pregunta personal y restablecimiento de contraseñas."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QLabel, QMessageBox

from ..auth import AuthError, AuthService, recoveryQuestions
from ..i18n import tr
from ..models import User
from .account_form import AccountDialog, secretInput


class RecoveryDialog(AccountDialog):
    """Permite recuperar una cuenta local sin mostrar la contraseña guardada."""

    def __init__(self, auth: AuthService, parent=None):
        """Muestra los usuarios activos y espera una selección antes de pedir datos."""
        super().__init__(
            auth,
            tr("Recuperar contraseña"),
            tr(
                "Elegí tu usuario de esta PC, respondé la pregunta y escribí la nueva contraseña dos veces."
            ),
            tr("Restablecer contraseña"),
            parent,
        )
        self.userCombo = QComboBox()
        self.userCombo.addItem(tr("Elegí tu usuario"), None)
        for userId, name in auth.localUsers():
            self.userCombo.addItem(name, userId)
        self.questionLabel = QLabel()
        self.questionLabel.setTextFormat(Qt.TextFormat.PlainText)
        self.questionLabel.setWordWrap(True)
        self.answerInput = secretInput()
        self.form.addRow(tr("Usuario"), self.userCombo)
        self.form.addRow(tr("Pregunta misteriosa"), self.questionLabel)
        self.form.addRow(tr("Respuesta"), self.answerInput)
        self.addNewPassword(tr("Nueva contraseña"))
        self.userCombo.currentIndexChanged.connect(self._selectUser)
        self.submit.clicked.connect(self._reset)
        self._selectUser()

    def _selectUser(self) -> None:
        """Limpia los datos del usuario anterior y muestra la pregunta del elegido."""
        userId = self.userCombo.currentData()
        key = self.auth.recoveryQuestion(userId) if userId is not None else None
        if key:
            message = tr(recoveryQuestions[key])
        elif userId is not None:
            message = tr("Esta cuenta no tiene pregunta. Pedile ayuda a un administrador.")
        else:
            message = tr("Seleccioná una cuenta para ver la pregunta.")
        self.questionLabel.setText(message)
        for field in (self.answerInput, self.passwordInput, self.confirmInput):
            field.clear()
            field.setEnabled(key is not None)
        self.submit.setEnabled(key is not None)

    def _reset(self) -> None:
        """Confirma el cambio únicamente si la cuenta está activa y la respuesta coincide."""
        try:
            self.auth.resetWithAnswer(
                self.userCombo.currentData(),
                self.answerInput.text(),
                self.passwordInput.text(),
                self.confirmInput.text(),
            )
        except AuthError as exc:
            QMessageBox.warning(self, tr("Recuperar contraseña"), str(exc))
            self.answerInput.clear()
            self.answerInput.setFocus()
            return
        QMessageBox.information(self, tr("Listo"), tr("Ingresá con tu contraseña nueva."))
        self.accept()


class QuestionDialog(AccountDialog):
    """Permite elegir, reemplazar o quitar la pregunta de la sesión actual."""

    def __init__(self, auth: AuthService, user: User, parent=None):
        """Solicita la clave vigente y muestra la pregunta actual sin su respuesta."""
        super().__init__(
            auth,
            tr("Pregunta misteriosa"),
            tr(
                "Ingresá tu contraseña actual. Elegí una pregunta y escribí la respuesta, o seleccioná la opción sin pregunta para desactivar la recuperación."
            ),
            tr("Guardar"),
            parent,
        )
        self.currentInput = secretInput()
        self.form.addRow(tr("Contraseña actual"), self.currentInput)
        self.addQuestion(auth.recoveryQuestion(user.id))
        self.submit.clicked.connect(self._save)

    def _save(self) -> None:
        """Guarda la preferencia solo después de verificar la contraseña actual."""
        try:
            self.auth.configureRecovery(self.currentInput.text(), self.questionData())
        except AuthError as exc:
            QMessageBox.warning(self, tr("No se pudo cambiar"), str(exc))
            return
        QMessageBox.information(
            self, tr("Listo"), tr("Configuración de recuperación guardada.")
        )
        self.accept()


class PasswordDialog(AccountDialog):
    """Pide al administrador la nueva contraseña por duplicado."""

    def __init__(self, auth: AuthService, username: str, parent=None):
        """Identifica la cuenta elegida y prepara los dos campos de clave."""
        super().__init__(
            auth,
            tr("Cambiar contraseña"),
            tr("Nueva contraseña para {user}:").format(user=username),
            tr("Guardar"),
            parent,
        )
        self.username = username
        self.addNewPassword(tr("Nueva contraseña"))
        self.submit.clicked.connect(self._save)

    def _save(self) -> None:
        """Actualiza la clave de la cuenta seleccionada si ambas entradas coinciden."""
        try:
            self.auth.changePassword(self.username, self.newPassword())
        except AuthError as exc:
            QMessageBox.warning(self, tr("No se pudo cambiar"), str(exc))
            return
        QMessageBox.information(self, tr("Listo"), tr("Contraseña actualizada."))
        self.accept()
