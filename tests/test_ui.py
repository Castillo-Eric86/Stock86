"""Pruebas de los diálogos y la ventana real de Qt sin abrir el escritorio."""

import os
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from inventory.auth import AuthService
from inventory.config import Config
from inventory.db import Database
from inventory.i18n import setLanguage
from inventory.models import Product
from inventory.preferences import PreferencesService
from inventory.repository import InventoryRepository

if find_spec("PySide6"):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"

    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton

    from inventory.ui.app import InventoryWindow
    from inventory.ui.login import LoginDialog
    from inventory.ui.recovery import PasswordDialog, QuestionDialog, RecoveryDialog
    from inventory.ui.register import RegisterDialog
    from inventory.ui.summary_dialog import SummaryDialog
    from inventory.ui.themes import applyTheme


@unittest.skipUnless(find_spec("PySide6"), "Requiere PySide6")
class WindowTest(unittest.TestCase):
    """Prueba las ventanas y los controles con una base temporal."""

    @classmethod
    def setUpClass(cls):
        """Prepara Qt para probar los diálogos sin abrir ventanas en el escritorio."""
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")
        cls.app.setQuitOnLastWindowClosed(False)
        applyTheme(cls.app, "dark")

    def setUp(self):
        """Abre una cuenta y un inventario de prueba independientes."""
        setLanguage("es")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.config = Config(
            sqlitePath=str(Path(tmp.name) / "test.db"),
            confirmExit=False,
            backupOnExit=False,
        )
        self.db = Database(self.config)
        self.db.initialize()
        self.auth = AuthService(self.db)
        self.user = self.auth.registerFirstAdmin("demo", "prueba!8")
        self.repo = InventoryRepository(self.db, self.user.id, self.auth)
        self.prefs = PreferencesService(self.db)
        self.window = InventoryWindow(
            self.db, self.repo, self.auth, self.prefs, self.user, self.config
        )
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        """Cierra los diálogos de prueba y restablece el idioma."""
        for window in self.app.topLevelWidgets():
            if isinstance(window, InventoryWindow) and window.isVisible():
                window.close()
            window.deleteLater()
        self.app.processEvents()
        setLanguage("es")

    def testRefreshReloadsExternalChanges(self):
        """Verifica que F5 muestre las modificaciones realizadas desde otra conexión."""
        self.repo.create(Product("Pan", 1500, 0, "Panadería"), self.user.username)
        QTest.keyClick(self.window, Qt.Key.Key_F5)
        self.assertEqual(self.window.model.rowCount(), 1)
        self.assertEqual(self.window.overview.values["out"].text(), "1")
        self.assertGreater(self.window.categoryCombo.findText("Panadería"), 0)

    def testEditAndDeleteUsingDialogs(self):
        """Prueba el alta, la edición y la eliminación desde los formularios."""

        def create():
            """Completa y guarda el formulario de alta de un producto."""
            dialog = self.app.activeModalWidget()
            dialog.nameInput.setText("Café")
            dialog.priceSpin.setValue(100)
            dialog.quantitySpin.setValue(9)
            dialog._save()

        def edit():
            """Modifica y guarda la cantidad del producto seleccionado."""
            dialog = self.app.activeModalWidget()
            dialog.quantitySpin.setValue(2)
            dialog._save()

        QTimer.singleShot(0, create)
        self.window.newAction.trigger()
        self.assertEqual(self.repo.listAll()[0]["quantity"], 9)
        self.window.table.selectRow(0)
        QTimer.singleShot(0, edit)
        self.window.editAction.trigger()
        self.assertEqual(self.repo.listAll()[0]["quantity"], 2)
        self.window.table.selectRow(0)
        with patch.object(
            QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes
        ):
            self.window.deleteAction.trigger()
        self.assertEqual(self.repo.listAll(), [])
        self.assertEqual(self.window.categoryCombo.count(), 1)

    def testLanguageKeepsSettingsOpen(self):
        """Verifica que el cambio de idioma mantenga abierta la pestaña de ajustes."""
        self.window.tabs.setCurrentIndex(1)
        self.window._changeLanguage(self.window.languageCombo.findData("en"))
        self.app.processEvents()
        new = self.app.inventoryWindow
        self.assertTrue(new.isVisible())
        self.assertEqual(new.tabs.currentIndex(), 1)
        self.assertEqual(new.tabs.tabText(1), "Settings")
        self.assertEqual(self.prefs.get(self.user.id, "language"), "en")

    def testSummaryCountsBeyondOnePage(self):
        """Comprueba que el resumen cuente los productos de todas las páginas."""
        self.repo.createMany([Product("A", 1, 1)] * 103, self.user.username)
        dialog = SummaryDialog(self.repo)
        self.assertEqual(dialog.overview.values["low"].text(), "103")

    def testNoSignupButtonUnlessEnabled(self):
        """Muestra el registro abierto solo si está habilitado."""
        for allowed in (False, True):
            self.config.allowRegistration = allowed
            login = LoginDialog(self.auth)
            buttons = [button.text() for button in login.findChildren(QPushButton)]
            self.assertEqual("Crear cuenta" in buttons, allowed)

    def testLoginEnterAuthenticatesOnce(self):
        """Verifica que presionar Enter ejecute un solo intento de ingreso."""
        dialog = LoginDialog(self.auth)
        dialog.usernameInput.setText("demo")
        dialog.passwordInput.setText("prueba!8")
        dialog.show()
        with patch.object(self.auth, "authenticate", wraps=self.auth.authenticate) as auth:
            QTest.keyClick(dialog.passwordInput, Qt.Key.Key_Return)
            auth.assert_called_once()
            self.assertEqual(dialog.user, self.user)

    def testAllRegistrationFormsRequireMatchingFields(self):
        """Prueba ambas confirmaciones en los tres formularios de alta."""
        db = Database(
            Config(sqlitePath=str(Path(self.config.sqlitePath).with_name("empty.db")))
        )
        db.initialize()
        self.config.allowRegistration = True
        for form in (
            LoginDialog(AuthService(db)),
            RegisterDialog(AuthService(self.db)),
            RegisterDialog(self.auth, managed=True),
        ):
            form.usernameInput.setText("ana")
            form.confirmUsernameInput.setText("Ana")
            form.passwordInput.setText("abc12345")
            form.confirmInput.setText("abc12345")
            with patch.object(QMessageBox, "warning") as warning:
                form.submit.click()
                self.assertIn("usuario", warning.call_args.args[2])
                form.confirmUsernameInput.setText("ana")
                form.confirmInput.setText("ABC12345")
                form.submit.click()
                self.assertIn("contraseñas", warning.call_args.args[2])
                form.passwordInput.setText("abc123456")
                form.confirmInput.setText("abc123456")
                form.submit.click()
                self.assertIn("8", warning.call_args.args[2])
                self.assertEqual(warning.call_count, 3)
            self.assertNotIn("ana", dict(form.auth.localUsers()).values())

    def testFirstRegistrationAndRecovery(self):
        """Recorre el alta del primer administrador y el cambio de clave con su respuesta."""
        db = Database(
            Config(sqlitePath=str(Path(self.config.sqlitePath).with_name("new.db")))
        )
        db.initialize()
        login = LoginDialog(AuthService(db))
        login.usernameInput.setText("eva")
        login.confirmUsernameInput.setText("eva")
        login.passwordInput.setText("12345678")
        login.confirmInput.setText("12345678")
        login.questionCombo.setCurrentIndex(login.questionCombo.findData("word"))
        login.answerInput.setText("girasol")
        login.submit.click()
        self.assertTrue(login.user.isAdmin)
        recovery = RecoveryDialog(AuthService(db))
        self.assertFalse(recovery.submit.isEnabled())
        recovery.userCombo.setCurrentIndex(recovery.userCombo.findData(login.user.id))
        self.assertIn("inventada", recovery.questionLabel.text())
        recovery.answerInput.setText("girasol")
        recovery.passwordInput.setText("nueva")
        recovery.confirmInput.setText("nueva")
        with patch.object(QMessageBox, "information"):
            recovery.submit.click()
        self.assertEqual(recovery.auth.authenticate("eva", "nueva"), login.user)

    def testSettingsAndSwitchingAccounts(self):
        """Comprueba que se borren los datos sensibles al cambiar la selección."""
        question = QuestionDialog(self.auth, self.user)
        question.currentInput.setText("prueba!8")
        question.questionCombo.setCurrentIndex(1)
        question.answerInput.setText("ciudad")
        with patch.object(QMessageBox, "information"):
            question.submit.click()
        second = self.auth.createUser("ana", "clave")
        recovery = RecoveryDialog(AuthService(self.db))
        recovery.userCombo.setCurrentIndex(recovery.userCombo.findData(self.user.id))
        self.assertTrue(recovery.submit.isEnabled())
        recovery.answerInput.setText("ciudad")
        recovery.passwordInput.setText("nueva")
        recovery.confirmInput.setText("nueva")
        recovery.userCombo.setCurrentIndex(recovery.userCombo.findData(second))
        self.assertFalse(recovery.submit.isEnabled())
        for field in (recovery.answerInput, recovery.passwordInput, recovery.confirmInput):
            self.assertEqual(field.text(), "")

    def testAdministratorPasswordConfirmation(self):
        """Evita que un error de escritura reemplace la clave desde Administración."""
        dialog = PasswordDialog(self.auth, self.user.username)
        dialog.passwordInput.setText("otra")
        dialog.confirmInput.setText("otrx")
        with patch.object(QMessageBox, "warning") as warning:
            dialog.submit.click()
            warning.assert_called_once()
        self.assertEqual(self.auth.authenticate("demo", "prueba!8"), self.user)

    def testManagedAndOpenRegistration(self):
        """Confirma el alta de operadores por ambas vías y el acceso de cada sesión."""
        self.config.allowRegistration = True
        for name, managed in (("luis", True), ("eva", False)):
            auth = self.auth if managed else AuthService(self.db)
            form = RegisterDialog(auth, managed=managed)
            form.usernameInput.setText(name)
            form.confirmUsernameInput.setText(name)
            form.passwordInput.setText("clave#A")
            form.confirmInput.setText("clave#A")
            form.questionCombo.setCurrentIndex(2)
            form.answerInput.setText("conejo")
            form.submit.click()
            userId = next(i for i, username in auth.localUsers() if username == name)
            self.assertEqual(auth.recoveryQuestion(userId), "story")
            if managed:
                auth.requireAdmin()
            else:
                self.assertEqual(form.user.id, userId)
