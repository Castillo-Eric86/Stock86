# Pruebas de importación y exportación CSV.

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from inventory.config import Config
from inventory.csv_io import exportCsv, importCsv
from inventory.db import Database
from inventory.models import Product
from inventory.repository import InventoryRepository


class CsvIoTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.directory = Path(self._tmp.name)
        config = Config(backend="sqlite", sqlitePath=str(self.directory / "test.db"))
        self.db = Database(config)
        self.db.initialize()
        self.repository = InventoryRepository(self.db, 1)

    def _create(self, name: str = "Arroz", price: float = 1.5, quantity: int = 10, **extra) -> int:
        return self.repository.create(
            Product(name=name, price=price, quantity=quantity, **extra), "tester"
        )

    def testExportNeutralizesFormulas(self) -> None:
        self._create(name="=cmd|'/C calc'!A0")
        path = self.directory / "export.csv"
        self.assertEqual(exportCsv(self.repository, path), 1)
        content = path.read_text(encoding="utf-8-sig")
        self.assertIn("'=cmd", content)

    def testImportAcceptsLegacyHeaders(self) -> None:
        path = self.directory / "import.csv"
        path.write_text(
            "nombre;categoria;precio;cantidad;stock_minimo;codigo_barras\n"
            "Leche;Lácteos;1,20;8;3;111\n"
            "Pan;Panadería;2.50;4;5;\n",
            encoding="utf-8",
        )
        imported, errors = importCsv(self.repository, path, "tester")
        self.assertEqual(imported, 2)
        self.assertEqual(errors, [])
        self.assertEqual(self.repository.getStatistics()["products"], 2)

    def testImportReportsInvalidAndDuplicateRows(self) -> None:
        self._create(name="Existente", barcode="999")
        path = self.directory / "import.csv"
        path.write_text(
            "name,price,quantity,barcode\n"
            "Nuevo,1.0,2,\n"
            "Repetido,1.0,2,999\n"
            "Malo,no-es-numero,2,\n",
            encoding="utf-8",
        )
        imported, errors = importCsv(self.repository, path, "tester")
        self.assertEqual(imported, 1)
        self.assertEqual(len(errors), 2)
        self.assertTrue(errors[0].startswith("Línea 3:"))
        self.assertTrue(errors[1].startswith("Línea 4:"))


if __name__ == "__main__":
    unittest.main()
