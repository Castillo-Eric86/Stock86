# Pruebas de preferencias por usuario.

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from inventory.config import Config
from inventory.db import Database
from inventory.preferences import PreferencesService


class PreferencesTest(unittest.TestCase):
    """Prueba la persistencia de los ajustes de cada cuenta."""

    def setUp(self) -> None:
        """Prepara una base temporal para guardar preferencias."""
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        config = Config(backend="sqlite", sqlitePath=str(Path(self._tmp.name) / "test.db"))
        self.db = Database(config)
        self.db.initialize()
        self.preferences = PreferencesService(self.db)

    def testSetGetAndUpdate(self) -> None:
        """Comprueba la lectura y actualización de valores de distintos tipos."""
        self.assertEqual(self.preferences.get(1, "theme", "dark"), "dark")
        self.preferences.set(1, "theme", "light")
        self.preferences.set(1, "page_size", 25)
        self.assertEqual(self.preferences.get(1, "theme"), "light")
        self.assertEqual(self.preferences.all(1), {"theme": "light", "page_size": 25})
        # Guardar de nuevo la misma clave actualiza el valor.
        self.preferences.set(1, "theme", "dark")
        self.assertEqual(self.preferences.get(1, "theme"), "dark")

    def testUsersAreIndependent(self) -> None:
        """Verifica que los cambios de una cuenta no afecten a otra."""
        self.preferences.set(1, "theme", "light")
        self.assertIsNone(self.preferences.get(2, "theme"))
        self.assertEqual(self.preferences.all(2), {})


if __name__ == "__main__":
    unittest.main()
