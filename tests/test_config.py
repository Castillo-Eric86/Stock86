# Pruebas de carga y guardado de configuración.

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from inventory.config import Config


class ConfigTest(unittest.TestCase):
    """Verifica la lectura y escritura de la configuración local."""

    def setUp(self) -> None:
        """Reserva un archivo de configuración temporal para cada prueba."""
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "config.ini"

    def testDefaultValues(self) -> None:
        """Comprueba los valores iniciales cuando falta el archivo."""
        cfg = Config.load(self.path)
        self.assertEqual(cfg.backend, "sqlite")
        self.assertEqual(cfg.theme, "dark")
        self.assertEqual(cfg.pageSize, 50)

    def testReadsThemeAndPageSize(self) -> None:
        """Verifica el tema y la cantidad de filas por página."""
        self.path.write_text("[ui]\ntheme = dark-blue\npage_size = 25\n", encoding="utf-8")
        cfg = Config.load(self.path)
        self.assertEqual(cfg.theme, "dark-blue")
        self.assertEqual(cfg.pageSize, 25)

    def testReadsLegacyKeys(self) -> None:
        """Comprueba que se reconozcan los nombres anteriores de los ajustes."""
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
        """Confirma que cambiar preferencias conserve la conexión configurada."""
        self.path.write_text(
            "[database]\nbackend = sqlite\nsqlite_path = mi.db\n[ui]\npage_size = 10\n",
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
        """Rechaza un motor de base de datos desconocido."""
        self.path.write_text("[database]\nbackend = mysql\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            Config.load(self.path)

    def testPercentPasswordIsLiteralAndPrivate(self):
        """Verifica que el signo de porcentaje se conserve y que la clave no se muestre."""
        self.path.write_text(
            "[database]\npg_password = ejemplo%1\npg_sslmode = verify-full\n"
            "[security]\nallow_registration = true\n",
            encoding="utf-8",
        )
        cfg = Config.load(self.path)
        self.assertNotIn("ejemplo", repr(cfg))
        self.assertTrue(cfg.allowRegistration)
        self.assertEqual(cfg.pgSslMode, "verify-full")
        cfg.save(self.path)
        self.assertEqual(Config.load(self.path).pgPassword, "ejemplo%1")


if __name__ == "__main__":
    unittest.main()
