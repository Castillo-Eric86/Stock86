"""Prueba opcional sobre un esquema temporal en una base PostgreSQL de pruebas."""

import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from secrets import token_hex, token_urlsafe
from unittest.mock import patch

from inventory.auth import AuthError, AuthService
from inventory.config import Config
from inventory.db import Database
from inventory.models import Product
from inventory.preferences import PreferencesService
from inventory.repository import InventoryRepository


@unittest.skipUnless(
    os.getenv("STOCK86_TEST_PG"), "Requiere una base PostgreSQL de pruebas"
)
class PostgresTest(unittest.TestCase):
    """Verifica las operaciones compartidas en una base PostgreSQL de prueba."""

    def testMultiUser(self):
        """Crea un esquema aislado y lo elimina al terminar la prueba."""
        import psycopg
        from psycopg import sql

        cfg = Config(
            backend="postgres",
            pgDatabase=os.environ["STOCK86_TEST_PG"],
            pgHost=os.environ.get("PGHOST", "localhost"),
            pgPort=int(os.environ.get("PGPORT", "5432")),
            pgUser=os.environ["PGUSER"],
        )
        schema = "stock86_test_" + token_hex(12)
        with psycopg.connect(
            host=cfg.pgHost,
            port=cfg.pgPort,
            dbname=cfg.pgDatabase,
            user=cfg.pgUser,
            autocommit=True,
        ) as conn:
            name = sql.Identifier(schema)
            conn.execute(sql.SQL("CREATE SCHEMA {}").format(name))
            try:
                with patch.dict(os.environ, {"PGOPTIONS": f"-c search_path={schema}"}):
                    self._exercise(Database(cfg))
            finally:
                conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(name))

    def _exercise(self, db):
        """Prueba registros simultáneos, inventarios independientes y preferencias."""
        db.initialize()
        db.initialize()
        password = token_urlsafe(6)

        def register(name):
            """Intenta crear el primer administrador desde una conexión independiente."""
            try:
                return AuthService(db).registerFirstAdmin(name, password)
            except AuthError:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            users = list(pool.map(register, ["uno", "dos"]))
        self.assertEqual(sum(bool(user) for user in users), 1)
        admin = next(user for user in users if user)
        auth = AuthService(db)
        with self.assertRaises(AuthError):
            auth.localUsers()
        with self.assertRaises(AuthError):
            auth.resetWithAnswer(admin.id, "respuesta", "ejemplo", "ejemplo")
        self.assertEqual(auth.authenticate(admin.username, password), admin)
        operator = auth.createUser("tres", password)
        repo = InventoryRepository(db, admin.id)
        product = Product("Cacao 70%", 25, 4, barcode="123")
        count, errors = repo.createMany(
            [product, product, Product("Pan", 1, 0)], admin.username
        )
        self.assertEqual(count, 2)
        self.assertEqual(len(errors), 1)
        self.assertEqual(repo.listProducts(search="%").total, 1)
        self.assertEqual(repo.getStatistics()["out"], 1)
        other = InventoryRepository(db, operator)
        item = other.create(product, "tres")
        self.assertIsNone(repo.getById(item))
        other.update(item, Product("Sal", 5, 7), "tres")
        other.delete(item, "tres")
        self.assertEqual(len(other.listAudit()), 3)
        preferences = PreferencesService(db)
        preferences.set(operator, "theme", "dark")
        preferences.setMany(operator, {"theme": "light", "page_size": 40})
        self.assertEqual(preferences.get(operator, "theme"), "light")
        auth.setActive(operator, False)
        self.assertIsNone(auth.authenticate("tres", password))
