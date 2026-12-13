# Pruebas de autenticación y gestión de usuarios.

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from inventory.auth import AuthService, DuplicateUserError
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

    def testInitialAdmin(self) -> None:
        password = self.auth.ensureInitialAdmin()
        self.assertIsNotNone(password)
        self.assertEqual(len(password), 16)
        self.assertIsNone(self.auth.ensureInitialAdmin())
        user = self.auth.authenticate("admin", password)
        self.assertIsNotNone(user)
        self.assertTrue(user.isAdmin)

    def testInitialAdminPasswordFromEnv(self) -> None:
        os.environ["INVENTORY_ADMIN_PASSWORD"] = "clave-fija-123"
        self.addCleanup(os.environ.pop, "INVENTORY_ADMIN_PASSWORD", None)
        self.assertEqual(self.auth.ensureInitialAdmin(), "clave-fija-123")
        self.assertIsNotNone(self.auth.authenticate("admin", "clave-fija-123"))

    def testWrongPassword(self) -> None:
        password = self.auth.ensureInitialAdmin()
        self.assertIsNone(self.auth.authenticate("admin", password + "x"))

    def testInactiveUser(self) -> None:
        password = self.auth.ensureInitialAdmin()
        admin = self.auth.listUsers()[0]
        self.auth.setActive(admin.id, False)
        self.assertIsNone(self.auth.authenticate("admin", password))

    def testDuplicateUser(self) -> None:
        self.auth.createUser("juan", "clave123")
        with self.assertRaises(DuplicateUserError):
            self.auth.createUser("juan", "otra123")

    def testChangePassword(self) -> None:
        self.auth.createUser("juan", "clave123")
        self.auth.changePassword("juan", "nueva456")
        self.assertIsNone(self.auth.authenticate("juan", "clave123"))
        self.assertIsNotNone(self.auth.authenticate("juan", "nueva456"))

    def testShortPassword(self) -> None:
        with self.assertRaises(Exception):
            self.auth.createUser("juan", "12")


if __name__ == "__main__":
    unittest.main()
