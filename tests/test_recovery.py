"""Pruebas de recuperación con cuentas y productos ficticios en SQLite."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from inventory.auth import AuthError, AuthService, SessionExpired
from inventory.config import Config
from inventory.db import Database
from inventory.models import Product
from inventory.repository import InventoryRepository


class RecoveryTest(unittest.TestCase):
    """Verifica el acceso local, la protección de respuestas y el cambio de clave."""

    def setUp(self):
        """Prepara una cuenta con pregunta y otra sesión sin identificar."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Database(Config(sqlitePath=str(Path(tmp.name) / "demo.db")))
        self.db.initialize()
        self.admin = AuthService(self.db)
        self.owner = self.admin.registerFirstAdmin(
            "marta", "inicio!8", recovery=("place", "Río  Azul")
        )
        self.guest = AuthService(self.db)

    def testResetPreservesInventoryAndRevokesSession(self):
        """Conserva productos y permisos, pero invalida la clave y la sesión anteriores."""
        repo = InventoryRepository(self.db, self.owner.id, self.admin)
        item = repo.create(Product("Café", 1234, 6), "marta")
        self.db.initialize()
        self.assertEqual(self.guest.recoveryQuestion(self.owner.id), "place")
        self.guest.resetWithAnswer(self.owner.id, "  RÍO azul  ", "nueva#08", "nueva#08")
        with self.assertRaises(SessionExpired):
            repo.getById(item)
        with self.assertRaises(AuthError):
            self.guest.listUsers()
        self.assertIsNone(self.guest.authenticate("marta", "inicio!8"))
        self.assertEqual(self.guest.authenticate("marta", "nueva#08"), self.owner)
        updated = InventoryRepository(self.db, self.owner.id, self.guest)
        self.assertEqual(updated.getById(item)["name"], "Café")

    def testNoPlaintext(self):
        """Comprueba que la respuesta tenga su propia sal y no se guarde como texto."""
        with self.db.connection() as connection:
            row = connection.execute(
                "SELECT r.respuesta_hash, r.salt, u.salt AS clave FROM recuperacion_local r "
                "JOIN usuarios u ON u.id = r.usuario_id"
            ).fetchone()
        self.assertNotIn("río azul", row["respuesta_hash"].casefold())
        self.assertNotEqual(row["salt"], row["clave"])

    def testValidationDoesNotChangePassword(self):
        """Rechaza respuestas erróneas, claves demasiado largas y confirmaciones distintas."""
        for answer, password, confirm in (
            ("", "clave", "clave"),
            ("otro lugar", "clave", "clave"),
            ("Río Azul", "clave", "Clave"),
            ("Río Azul", "123456789", "123456789"),
            ("Río Azul", "   ", "   "),
        ):
            with self.assertRaises(AuthError):
                self.guest.resetWithAnswer(self.owner.id, answer, password, confirm)
        self.assertEqual(self.guest.authenticate("marta", "inicio!8"), self.owner)

    def testAccountSelectionAndIsolation(self):
        """Ofrece solo cuentas activas y comprueba la respuesta de la cuenta elegida."""
        user = self.admin.createUser("ana", "1234", recovery=("song", "melodía"))
        inactive = self.admin.createUser("eva", "1234", recovery=("word", "ejemplo"))
        self.admin.setActive(inactive, False)
        self.assertEqual(self.guest.localUsers(), [(user, "ana"), (self.owner.id, "marta")])
        self.assertEqual(self.guest.recoveryQuestion(user), "song")
        self.assertIsNone(self.guest.recoveryQuestion(inactive))
        for userId, answer in (
            (user, "Río Azul"),
            (inactive, "ejemplo"),
            (9999, "ejemplo"),
        ):
            with self.assertRaises(AuthError):
                self.guest.resetWithAnswer(userId, answer, "nueva", "nueva")

    def testOptionalQuestionAndSettings(self):
        """Solo el titular con su clave vigente puede configurar y quitar su pregunta."""
        user = self.admin.createUser("ana", "actual")
        self.assertIsNone(self.guest.recoveryQuestion(user))
        with self.assertRaises(AuthError):
            self.guest.configureRecovery("actual", ("word", "girasol"))
        self.guest.authenticate("ana", "actual")
        with self.assertRaises(AuthError):
            self.guest.configureRecovery("fallida", ("word", "girasol"))
        self.assertIsNone(self.guest.recoveryQuestion(user))
        self.guest.configureRecovery("actual", ("word", "girasol"))
        self.assertEqual(self.guest.recoveryQuestion(user), "word")
        self.guest.configureRecovery("actual", None)
        with self.assertRaises(AuthError):
            self.guest.resetWithAnswer(user, "girasol", "nueva", "nueva")

    def testIncompleteRegistrationRollsBack(self):
        """Descarta el alta completa cuando falta la respuesta o la pregunta es inválida."""
        for invalid in (("place", " "), ("inexistente", "algo")):
            with self.assertRaises(AuthError):
                self.admin.createUser("ana", "clave", recovery=invalid)
        self.assertEqual(self.guest.localUsers(), [(self.owner.id, "marta")])

    def testPausePersistsAndExpires(self):
        """Mantiene la pausa al reabrir la app sin bloquear el ingreso normal."""
        with patch("inventory.auth.time.time", return_value=1000):
            for _ in range(5):
                with self.assertRaises(AuthError):
                    self.guest.resetWithAnswer(
                        self.owner.id, "incorrecta", "nueva", "nueva"
                    )
            reopened = AuthService(self.db)
            with self.assertRaisesRegex(AuthError, "pausó"):
                reopened.resetWithAnswer(self.owner.id, "río azul", "nueva", "nueva")
            self.assertEqual(reopened.authenticate("marta", "inicio!8"), self.owner)
        with patch("inventory.auth.time.time", return_value=1301):
            reopened.resetWithAnswer(self.owner.id, "río azul", "nueva", "nueva")
        self.assertEqual(self.guest.authenticate("marta", "nueva"), self.owner)

    def testRemoteRecoveryDisabled(self):
        """Comprueba que las opciones locales nunca consulten las cuentas del servidor."""
        auth = AuthService(Database(Config(backend="postgres")))
        with self.assertRaises(AuthError):
            auth.localUsers()
        with self.assertRaises(AuthError):
            auth.recoveryQuestion(1)
        with self.assertRaises(AuthError):
            auth.resetWithAnswer(1, "respuesta", "nueva", "nueva")
