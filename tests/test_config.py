# Pruebas de carga y guardado de configuración.

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from inventory.config import Config


class ConfigTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "config.ini"

    def testDefaultValues(self) -> None:
        cfg = Config.load(self.path)
        self.assertEqual(cfg.backend, "sqlite")
        self.assertEqual(cfg.theme, "dark")
        self.assertEqual(cfg.pageSize, 50)

    def testReadsThemeAndPageSize(self) -> None:
        self.path.write_text(
            "[ui]\ntheme = dark-blue\npage_size = 25\n", encoding="utf-8"
        )
        cfg = Config.load(self.path)
        self.assertEqual(cfg.theme, "dark-blue")
        self.assertEqual(cfg.pageSize, 25)

    def testReadsLegacyKeys(self) -> None:
        # Las configuraciones viejas en español deben seguir funcionando.
        self.path.write_text(
            "[ui]\ntema = oscuro\npagina_tamano = 30\nconfirmar_salida = false\n",
            encoding="utf-8",
        )
        cfg = Config.load(self.path)
        self.assertEqual(cfg.theme, "oscuro")
        self.assertEqual(cfg.pageSize, 30)
        self.assertFalse(cfg.confirmExit)

    def testSaveKeepsOtherValues(self) -> None:
        self.path.write_text(
            "[database]\nbackend = sqlite\nsqlite_path = mi.db\n"
            "[ui]\npage_size = 10\n",
            encoding="utf-8",
        )
        cfg = Config.load(self.path)
        cfg.theme = "high-contrast"
        cfg.language = "en"
        cfg.confirmExit = False
        cfg.backupOnExit = False
        cfg.save(self.path)
        reloaded = Config.load(self.path)
        self.assertEqual(reloaded.theme, "high-contrast")
        self.assertEqual(reloaded.language, "en")
        self.assertFalse(reloaded.confirmExit)
        self.assertFalse(reloaded.backupOnExit)
        self.assertEqual(reloaded.pageSize, 10)
        self.assertEqual(reloaded.sqlitePath, "mi.db")

    def testInvalidBackend(self) -> None:
        self.path.write_text("[database]\nbackend = mysql\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            Config.load(self.path)


if __name__ == "__main__":
    unittest.main()
