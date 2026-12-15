"""Controles comunes para ingresar, registrar una cuenta y cambiar la contraseña."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from ..auth import (
    AuthError,
    AuthService,
    Recovery,
    maxPasswordLength,
    recoveryQuestions,
)
from ..i18n import tr


def secretInput(placeholder: str = "") -> QLineEdit:
    """Crea un campo que oculta la clave o la respuesta mientras se escribe."""
    field = QLineEdit()
    field.setEchoMode(QLineEdit.EchoMode.Password)
    field.setPlaceholderText(placeholder)
    return field


class AccountDialog(QDialog):
    """Mantiene el mismo orden de campos y botones en los formularios de acceso."""

    def __init__(self, auth: AuthService, title: str, note: str, action: str, parent=None):
        """Arma el encabezado, el formulario y las acciones del diálogo."""
        super().__init__(parent)
        self.auth = auth
        self.setWindowTitle(f"{title} - Stock86")
        self.setMinimumWidth(510)
        self.setModal(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        heading = QLabel(title)
        heading.setObjectName("title")
        layout.addWidget(heading)
        self.note = QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        self.note.setText(note)
        layout.addWidget(self.note)
        self.form = QFormLayout()
        self.form.setSpacing(10)
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        layout.addLayout(self.form)
        self.buttons = QHBoxLayout()
        self.buttons.addStretch()
        cancel = QPushButton(tr("Cancelar"))
        cancel.clicked.connect(self.reject)
        self.buttons.addWidget(cancel)
        self.submit = QPushButton(action)
        self.submit.setObjectName("primary")
        self.submit.setDefault(True)
        self.buttons.addWidget(self.submit)
        layout.addLayout(self.buttons)

    def addNewPassword(self, label: str) -> None:
        """Pide la clave dos veces y muestra el límite sin recortar lo que se pega."""
        self.passwordInput = secretInput(
            tr("Máximo {count} caracteres").format(count=maxPasswordLength)
        )
        self.confirmInput = secretInput()
        self.form.addRow(label, self.passwordInput)
        self.form.addRow(tr("Repetir contraseña"), self.confirmInput)

    def newPassword(self) -> str:
        """Valida la clave y su confirmación antes de guardar cambios."""
        return self.auth.confirmedPassword(
            self.passwordInput.text(), self.confirmInput.text()
        )

    def addRegistration(self) -> None:
        """Pide primero los dos nombres de usuario y después las dos contraseñas."""
        self.usernameInput = QLineEdit()
        self.confirmUsernameInput = QLineEdit()
        self.form.addRow(tr("Usuario"), self.usernameInput)
        self.form.addRow(tr("Repetir usuario"), self.confirmUsernameInput)
        self.addNewPassword(tr("Contraseña"))
        if self.auth.db.backend == "sqlite":
            self.addQuestion()

    def registrationData(self) -> tuple[str, str, Recovery | None]:
        """Valida ambos pares de campos y reúne los datos del registro."""
        username = self.usernameInput.text()
        if not username.strip():
            raise AuthError(tr("El nombre de usuario no puede estar vacío."))
        if username != self.confirmUsernameInput.text():
            self.confirmUsernameInput.setFocus()
            raise AuthError(tr("Los nombres de usuario no coinciden."))
        password = self.newPassword()
        recovery = self.questionData() if self.auth.db.backend == "sqlite" else None
        return username.strip(), password, recovery

    def addQuestion(self, current: str | None = None) -> None:
        """Ofrece preguntas opcionales y deja la respuesta anterior en privado."""
        self.questionCombo = QComboBox()
        self.questionCombo.addItem(tr("Sin pregunta de recuperación"), None)
        for key, question in recoveryQuestions.items():
            self.questionCombo.addItem(tr(question), key)
        self.answerInput = secretInput(tr("Elegí una respuesta difícil de adivinar"))
        self.form.addRow(tr("Pregunta misteriosa"), self.questionCombo)
        self.form.addRow(tr("Respuesta"), self.answerInput)
        self.questionCombo.setCurrentIndex(max(self.questionCombo.findData(current), 0))
        self.questionCombo.currentIndexChanged.connect(self._questionChanged)
        self._questionChanged()

    def _questionChanged(self) -> None:
        """Descarta la respuesta al elegir otra pregunta o desactivar la recuperación."""
        self.answerInput.clear()
        self.answerInput.setEnabled(self.questionCombo.currentData() is not None)

    def questionData(self) -> Recovery | None:
        """Exige una respuesta solo cuando se eligió una pregunta."""
        question = self.questionCombo.currentData()
        if question is None:
            return None
        if not self.answerInput.text().strip():
            self.answerInput.setFocus()
            raise AuthError(tr("Elegí una pregunta y escribí tu respuesta."))
        return question, self.answerInput.text()
