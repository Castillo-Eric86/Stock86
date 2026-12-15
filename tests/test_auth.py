"""Pruebas de autenticación, registro y gestión de usuarios."""

import hashlib
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from inventory.auth import AuthError, AuthService, DuplicateUserError, SessionExpired
from inventory.config import Config
from inventory.db import Database
from inventory.repository import InventoryRepository

PASSWORD = "prueba!8"
OTHER = "otra#789"


class AuthTest(unittest.TestCase):
    """Comprueba el registro, el inicio de sesión y los permisos de cada cuenta."""

    def setUp(self):
        """Crea una base temporal sin usuarios para cada prueba."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Database(Config(sqlitePath=str(Path(tmp.name) / "test.db")))
        self.db.initialize()
        self.auth = AuthService(self.db)

    def testFirstAdminRegistration(self):
        """Verifica que la primera cuenta sea administradora y pueda ingresar."""
        self.assertFalse(self.auth.hasUsers())
        user = self.auth.registerFirstAdmin("jefa", PASSWORD)
        self.assertTrue(user.isAdmin)
        self.assertTrue(self.auth.hasUsers())
        self.assertIsNotNone(self.auth.authenticate("jefa", PASSWORD))

    def testFirstAdminOnlyOnce(self):
        """Impide repetir el alta del primer administrador."""
        self.auth.registerFirstAdmin("jefa", PASSWORD)
        with self.assertRaises(AuthError):
            self.auth.registerFirstAdmin("otro", PASSWORD)

    def testConcurrentFirstAdmin(self):
        """Simula dos registros simultáneos y comprueba que solo uno se concrete."""

        def register(name):
            """Intenta el alta desde una sesión independiente."""
            try:
                return AuthService(self.db).registerFirstAdmin(name, PASSWORD)
            except AuthError:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(register, ["uno", "dos"]))
        self.assertEqual(sum(bool(user) for user in results), 1)

    def testOpenRegistrationCreatesOperator(self):
        """Comprueba que el registro abierto cree operadores después del alta inicial."""
        self.db.config.allowRegistration = True
        with self.assertRaises(AuthError):
            self.auth.register("juan", PASSWORD)
        self.auth.registerFirstAdmin("jefa", PASSWORD)
        user = self.auth.register("juan", PASSWORD)
        self.assertFalse(user.isAdmin)
        self.assertEqual(user.role, "operador")
        self.assertIsNotNone(self.auth.authenticate("juan", PASSWORD))

    def testSignupDisabledByDefault(self):
        """Verifica que el registro abierto empiece desactivado."""
        self.auth.registerFirstAdmin("jefa", PASSWORD)
        with self.assertRaises(AuthError):
            self.auth.register("juan", PASSWORD)

    def testWrongPassword(self):
        """Comprueba que una clave incorrecta quite el acceso de la sesión anterior."""
        self.auth.registerFirstAdmin("jefa", PASSWORD)
        self.assertIsNone(self.auth.authenticate("jefa", OTHER))
        with self.assertRaises(AuthError):
            self.auth.listUsers()

    def testInactiveUser(self):
        """Impide el ingreso de una cuenta desactivada."""
        self.auth.registerFirstAdmin("jefa", PASSWORD)
        userId = self.auth.createUser("juan", PASSWORD)
        self.auth.setActive(userId, False)
        self.assertIsNone(self.auth.authenticate("juan", PASSWORD))

    def testDuplicateUser(self):
        """Verifica que cada nombre de usuario se use una sola vez."""
        self.auth.registerFirstAdmin("jefa", PASSWORD)
        self.auth.createUser("juan", PASSWORD)
        with self.assertRaises(DuplicateUserError):
            self.auth.createUser("juan", OTHER)

    def testChangePassword(self):
        """Confirma que la clave nueva reemplace a la anterior."""
        self.auth.registerFirstAdmin("jefa", PASSWORD)
        self.auth.createUser("juan", PASSWORD)
        self.auth.changePassword("juan", OTHER)
        self.assertIsNone(self.auth.authenticate("juan", PASSWORD))
        self.assertIsNotNone(self.auth.authenticate("juan", OTHER))

    def testChangeRole(self):
        """Comprueba la promoción a administrador y el rechazo de roles desconocidos."""
        self.auth.registerFirstAdmin("jefa", PASSWORD)
        userId = self.auth.createUser("juan", PASSWORD)
        self.auth.changeRole(userId, "admin")
        promoted = next(u for u in self.auth.listUsers() if u.id == userId)
        self.assertTrue(promoted.isAdmin)
        with self.assertRaises(AuthError):
            self.auth.changeRole(userId, "inventado")

    def testNewPasswordPolicy(self):
        """Prueba el límite de ocho caracteres y el rechazo de claves vacías."""
        for password in ("", " " * 8, "x" * 9):
            with self.assertRaises(AuthError):
                self.auth.registerFirstAdmin("jefa", password)
        self.auth.registerFirstAdmin("jefa", "x" * 8)
        with self.assertRaises(AuthError):
            self.auth.changePassword("jefa", "demasiado larga")

    def testLegacyPasswordUpgradedOnlyAfterLogin(self):
        """Verifica la actualización del formato anterior al ingresar con la clave correcta."""
        salt = bytes(range(16))
        old = hashlib.pbkdf2_hmac("sha256", b"1234", salt, 200_000).hex()
        with self.db.connection() as connection:
            connection.execute(
                "INSERT INTO usuarios (username, password_hash, salt, creado_en) "
                "VALUES ('juan', ?, ?, '2025-01-01')",
                (old, salt.hex()),
            )
        self.assertIsNone(self.auth.authenticate("juan", OTHER))
        self.assertIsNotNone(self.auth.authenticate("juan", "1234"))
        with self.db.connection() as connection:
            row = connection.execute("SELECT * FROM usuarios").fetchone()
            self.assertTrue(row["password_hash"].startswith("pbkdf2_sha256$600000$"))
            self.assertNotEqual(row["salt"], salt.hex())
        self.assertIsNotNone(self.auth.authenticate("juan", "1234"))

    def testAdminCannotLockThemselvesOut(self):
        """Evita que un administrador se quite sus propios permisos."""
        user = self.auth.registerFirstAdmin("jefa", PASSWORD)
        with self.assertRaises(AuthError):
            self.auth.setActive(user.id, False)
        with self.assertRaises(AuthError):
            self.auth.changeRole(user.id, "operador")

    def testAdminPermissionsRechecked(self):
        """Comprueba que un cambio de rol afecte también a las sesiones abiertas."""
        admin = self.auth.registerFirstAdmin("jefa", PASSWORD)
        otherId = self.auth.createUser("juan", PASSWORD, "admin")
        other = AuthService(self.db)
        other.authenticate("juan", PASSWORD)
        self.auth.changeRole(otherId, "operador")
        with self.assertRaises(AuthError):
            other.createUser("otra", PASSWORD, "admin")
        with self.assertRaises(AuthError):
            other.changePassword("jefa", OTHER)
        with self.assertRaises(AuthError):
            other.setActive(admin.id, False)
        with self.assertRaises(AuthError):
            other.changeRole(otherId, "admin")
        self.auth.changeRole(otherId, "admin")
        self.auth.setActive(otherId, False)
        with self.assertRaises(AuthError):
            other.listUsers()

    def testRevokedSessionCannotUseInventory(self):
        """Impide consultar el inventario con una sesión invalidada."""
        self.auth.registerFirstAdmin("jefa", PASSWORD)
        userId = self.auth.createUser("juan", PASSWORD)
        session = AuthService(self.db)
        session.authenticate("juan", PASSWORD)
        repo = InventoryRepository(self.db, userId, session)
        self.assertEqual(repo.listAll(), [])
        self.auth.changePassword("juan", OTHER)
        with self.assertRaises(SessionExpired):
            repo.listAll()
        session.authenticate("juan", OTHER)
        self.auth.setActive(userId, False)
        with self.assertRaises(SessionExpired):
            repo.getStatistics()
        self.auth.changePassword("jefa", OTHER)
        self.assertEqual(len(self.auth.listUsers()), 2)

    def testExistingLongPasswordStillWorks(self):
        """Permite ingresar con una clave larga de la versión anterior sin recortarla."""
        digest, salt = self.auth._newHash("mi contraseña anterior")
        with self.db.connection() as connection:
            connection.execute(
                "INSERT INTO usuarios (username, password_hash, salt, rol, creado_en) "
                "VALUES ('ana', ?, ?, 'admin', '2026-01-01')",
                (digest, salt),
            )
        self.assertIsNone(self.auth.authenticate("ana", "mi contr"))
        self.assertIsNotNone(self.auth.authenticate("ana", "mi contraseña anterior"))
        self.auth.configureRecovery("mi contraseña anterior", ("word", "girasol"))
        self.assertEqual(self.auth.recoveryQuestion(1), "word")
