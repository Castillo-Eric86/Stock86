# Pruebas de autenticación, registro y gestión de usuarios.

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from inventory.auth import AuthError, AuthService, DuplicateUserError
from inventory.config import Config
from inventory.db import Database


class AuthTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        config = Config(
            backend="sqlite", sqlitePath=str(Path(self._tmp.name) / "test.db")
        )
        self.db = Database(config)
        self.db.initialize()
        self.auth = AuthService(self.db)

    def testFirstAdminRegistration(self) -> None:
        self.assertFalse(self.auth.hasUsers())
        user = self.auth.registerFirstAdmin("jefa", "clave123")
        self.assertTrue(user.isAdmin)
        self.assertTrue(self.auth.hasUsers())
        self.assertIsNotNone(self.auth.authenticate("jefa", "clave123"))

    def testFirstAdminOnlyOnce(self) -> None:
        self.auth.registerFirstAdmin("jefa", "clave123")
        with self.assertRaises(AuthError):
            self.auth.registerFirstAdmin("otro", "clave123")

    def testOpenRegistrationCreatesOperator(self) -> None:
        user = self.auth.register("juan", "clave123")
        self.assertFalse(user.isAdmin)
        self.assertEqual(user.role, "operador")
        self.assertIsNotNone(self.auth.authenticate("juan", "clave123"))

    def testWrongPassword(self) -> None:
        self.auth.registerFirstAdmin("jefa", "clave123")
        self.assertIsNone(self.auth.authenticate("jefa", "clave123x"))

    def testInactiveUser(self) -> None:
        self.auth.registerFirstAdmin("jefa", "clave123")
        admin = self.auth.listUsers()[0]
        self.auth.setActive(admin.id, False)
        self.assertIsNone(self.auth.authenticate("jefa", "clave123"))

    def testDuplicateUser(self) -> None:
        self.auth.createUser("juan", "clave123")
        with self.assertRaises(DuplicateUserError):
            self.auth.createUser("juan", "otra123")

    def testChangePassword(self) -> None:
        self.auth.createUser("juan", "clave123")
        self.auth.changePassword("juan", "nueva456")
        self.assertIsNone(self.auth.authenticate("juan", "clave123"))
        self.assertIsNotNone(self.auth.authenticate("juan", "nueva456"))

    def testChangeRole(self) -> None:
        self.auth.registerFirstAdmin("jefa", "clave123")
        user = self.auth.register("juan", "clave123")
        self.auth.changeRole(user.id, "admin")
        promoted = next(u for u in self.auth.listUsers() if u.id == user.id)
        self.assertTrue(promoted.isAdmin)
        with self.assertRaises(AuthError):
            self.auth.changeRole(user.id, "inventado")

    def testShortPassword(self) -> None:
        with self.assertRaises(Exception):
            self.auth.createUser("juan", "12")


if __name__ == "__main__":
    unittest.main()
