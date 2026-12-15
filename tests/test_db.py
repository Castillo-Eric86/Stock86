# Pruebas de migración de bases creadas por versiones anteriores.

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from inventory.config import Config
from inventory.db import Database
from inventory.models import Product
from inventory.repository import DuplicateError, InventoryRepository

# Esquema de la versión anterior al multiusuario: sin usuario_id y con el
# código de barras único en toda la tabla.
_oldSchema = """
CREATE TABLE usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    rol TEXT NOT NULL DEFAULT 'operador',
    activo INTEGER NOT NULL DEFAULT 1,
    creado_en TEXT NOT NULL
);
CREATE TABLE inventario (
    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    precio REAL NOT NULL CHECK (precio >= 0),
    cantidad INTEGER NOT NULL DEFAULT 0 CHECK (cantidad >= 0),
    categoria TEXT NOT NULL DEFAULT 'General',
    stock_minimo INTEGER NOT NULL DEFAULT 5 CHECK (stock_minimo >= 0),
    codigo_barras TEXT UNIQUE,
    creado_en TEXT NOT NULL,
    actualizado_en TEXT NOT NULL,
    creado_por TEXT,
    actualizado_por TEXT
);
CREATE TABLE auditoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario TEXT NOT NULL,
    accion TEXT NOT NULL,
    entidad TEXT NOT NULL,
    entidad_id INTEGER,
    detalle TEXT,
    fecha TEXT NOT NULL
);
INSERT INTO usuarios (username, password_hash, salt, rol, creado_en)
VALUES ('admin', 'hash', 'salt', 'admin', '2024-01-01 10:00:00');
INSERT INTO inventario (nombre, precio, cantidad, creado_en, actualizado_en,
                        creado_por, actualizado_por, codigo_barras)
VALUES ('Arroz', 1.5, 10, '2024-01-01 10:00:00', '2024-01-01 10:00:00',
        'admin', 'admin', '123456');
INSERT INTO auditoria (usuario, accion, entidad, entidad_id, detalle, fecha)
VALUES ('admin', 'CREATE', 'inventory', 1, 'Arroz', '2024-01-01 10:00:00');
"""


class MigrationTest(unittest.TestCase):
    """Comprueba la actualización de bases anteriores al modo multiusuario."""

    def setUp(self) -> None:
        """Crea una base temporal con el esquema de la versión anterior."""
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "old.db"
        raw = sqlite3.connect(self.path)
        raw.executescript(_oldSchema)
        raw.commit()
        raw.close()
        self.db = Database(Config(backend="sqlite", sqlitePath=str(self.path)))

    def testLegacyRowsGetAnOwner(self) -> None:
        """Verifica la asignación de productos y movimientos a su cuenta."""
        self.db.initialize()
        repository = InventoryRepository(self.db, 1)
        page = repository.listProducts()
        self.assertEqual(page.total, 1)
        self.assertEqual(page.rows[0]["name"], "Arroz")
        # La auditoría vieja también queda asociada al usuario.
        self.assertEqual(len(repository.listAudit()), 1)

    def testBarcodeIsUniquePerUserAfterMigration(self) -> None:
        """Comprueba que el código de barras sea único dentro de cada inventario."""
        self.db.initialize()
        first = InventoryRepository(self.db, 1)
        second = InventoryRepository(self.db, 2)
        # Otro usuario puede repetir el mismo código de barras.
        second.create(
            Product(name="Arroz de otra tienda", price=2, quantity=3, barcode="123456"),
            "otro",
        )
        self.assertEqual(first.listProducts().total, 1)
        self.assertEqual(second.listProducts().total, 1)
        # Y dentro del mismo usuario sigue sin permitirse repetirlo.
        with self.assertRaises(DuplicateError):
            first.create(
                Product(name="Repetido", price=1, quantity=1, barcode="123456"),
                "admin",
            )

    def testInitializeIsIdempotent(self) -> None:
        """Confirma que inicializar dos veces la base conserve los datos."""
        self.db.initialize()
        self.db.initialize()
        self.assertEqual(InventoryRepository(self.db, 1).listProducts().total, 1)


if __name__ == "__main__":
    unittest.main()
