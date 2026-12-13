# Pruebas del sistema de traducciones.

from __future__ import annotations

import unittest

from inventory.i18n import currentLanguage, setLanguage, tr


class I18nTest(unittest.TestCase):
    def tearDown(self) -> None:
        setLanguage("es")

    def test_spanish_is_default(self) -> None:
        setLanguage("es")
        self.assertEqual(tr("Entrar"), "Entrar")

    def test_english_translation(self) -> None:
        setLanguage("en")
        self.assertEqual(tr("Entrar"), "Sign in")
        self.assertEqual(tr("Ajustes"), "Settings")

    def test_unknown_text_falls_back(self) -> None:
        setLanguage("en")
        self.assertEqual(tr("Texto sin traducción"), "Texto sin traducción")

    def test_unknown_language_falls_back_to_spanish(self) -> None:
        setLanguage("fr")
        self.assertEqual(currentLanguage(), "es")
        self.assertEqual(tr("Entrar"), "Entrar")


if __name__ == "__main__":
    unittest.main()
