import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from inventory.backup import createBackup
from inventory.config import Config
from inventory.db import Database
from inventory.models import Product
from inventory.repository import InventoryRepository


class BackupTest(unittest.TestCase):
    """Prueba la creación y limpieza de respaldos locales."""

    def setUp(self):
        """Prepara carpetas temporales para la base y sus copias."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.cfg = Config(
            sqlitePath=str(self.path / "data.db"), backupDir=str(self.path / "copias")
        )
        self.db = Database(self.cfg)
        self.db.initialize()

    def testBackupCanBeReadAndNamesAreUnique(self):
        """Comprueba que dos copias simultáneas sean legibles y tengan nombres distintos."""
        repo = InventoryRepository(self.db, 1)
        with patch("inventory.backup.datetime") as clock:
            clock.now.return_value.strftime.return_value = "20261214-090000-000001"
            empty = createBackup(self.db, self.cfg)
            repo.create(Product("Arroz", 2, 4), "demo")
            full = createBackup(self.db, self.cfg)
        self.assertNotEqual(empty, full)
        for path, expected in ((empty, 0), (full, 1)):
            with closing(sqlite3.connect(path)) as conn:
                self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                self.assertEqual(
                    conn.execute("SELECT COUNT(*) FROM inventario").fetchone()[0], expected
                )
            if os.name == "posix":
                self.assertEqual(path.stat().st_mode & 0o077, 0)

    def testRotationOnlyDeletesBackups(self):
        """Verifica que la limpieza respete las bases ajenas a la rotación."""
        self.cfg.backupKeep = 1
        directory = Path(self.cfg.backupDir)
        directory.mkdir()
        old = directory / "data-20240201-122000.db"
        old.touch()
        unrelated = directory / "data-ventas.db"
        unrelated.touch()
        createBackup(self.db, self.cfg)
        latest = createBackup(self.db, self.cfg)
        self.assertEqual(set(directory.iterdir()), {latest, unrelated})

    def testMissingSourceDoesNotCreateEmptyBackup(self):
        """Evita crear un respaldo vacío si falta la base de origen."""
        self.cfg.sqlitePath = str(self.path / "no-existe.db")
        with self.assertRaises(FileNotFoundError):
            createBackup(self.db, self.cfg)
        self.assertFalse(Path(self.cfg.sqlitePath).exists())
