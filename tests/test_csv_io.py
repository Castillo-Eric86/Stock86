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
    """Comprueba la importación y exportación del inventario."""

    def setUp(self) -> None:
        """Prepara una base y una carpeta aisladas para los archivos de prueba."""
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.directory = Path(self._tmp.name)
        config = Config(backend="sqlite", sqlitePath=str(self.directory / "test.db"))
        self.db = Database(config)
        self.db.initialize()
        self.repository = InventoryRepository(self.db, 1)

    def _create(
        self, name: str = "Arroz", price: float = 1.5, quantity: int = 10, **extra
    ) -> int:
        """Carga un producto de ejemplo con los datos indicados."""
        return self.repository.create(
            Product(name=name, price=price, quantity=quantity, **extra), "tester"
        )

    def testExportNeutralizesFormulas(self) -> None:
        """Comprueba que los nombres con formato de fórmula se exporten como texto."""
        self._create(name="=cmd|'/C calc'!A0")
        path = self.directory / "export.csv"
        self.assertEqual(exportCsv(self.repository, path), 1)
        content = path.read_text(encoding="utf-8-sig")
        self.assertIn("'=cmd", content)

    def testImportAcceptsLegacyHeaders(self) -> None:
        """Verifica que se puedan importar los encabezados anteriores en español."""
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
        """Revisa el número de línea informado para datos inválidos y códigos repetidos."""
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

    def testInvalidNumbersAndExtraColumnsDoNotLoseGoodRows(self):
        """Comprueba que los errores de una fila no descarten las filas válidas."""
        path = self.directory / "import.csv"
        path.write_text(
            "name;price;quantity;min_stock\n"
            "Leche;1.234,56;6;1\n"
            "Café;12;2;3;4\n"
            "Té;15;2,5;4\n"
            "Harina;inf;1;4\n"
            "Yerba;NaN;2;3\n"
            "Sal;12;-1;0\n"
            "Pan;20;4;0,8\n"
            "Agua;1.234;1;1\n"
            "Arroz;1,234.56;1;0\n",
            encoding="utf-8",
        )
        imported, errors = importCsv(self.repository, path, "tester")
        self.assertEqual(imported, 2)
        self.assertEqual(len(errors), 7)
        self.assertEqual([row["price"] for row in self.repository.listAll()], [1234.56] * 2)
        self.assertEqual(self.repository.listAll()[0]["min_stock"], 0)

    def testInvalidHeaderDoesNotWriteAnything(self):
        """Evita cambios en la base cuando los encabezados son incorrectos."""
        path = self.directory / "import.csv"
        for header in ("id;price", "name;nombre", "name;price;price"):
            path.write_text(header + "\nPan;1\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                importCsv(self.repository, path, "tester")
        self.assertEqual(self.repository.listAll(), [])

    def testExportProtectsTextColumns(self):
        """Comprueba la protección de las columnas de texto al exportar."""
        import csv

        self._create(name="  =1+2", category="\ttexto", barcode="＋123")
        path = self.directory / "export.csv"
        exportCsv(self.repository, path)
        with path.open(encoding="utf-8-sig") as file:
            row = next(csv.DictReader(file, delimiter=";"))
        for key in ("name", "category", "barcode"):
            self.assertTrue(row[key].startswith("'"))

    def testExportFailureLeavesPreviousFile(self):
        """Conserva el archivo anterior si la exportación se interrumpe."""
        from unittest.mock import patch

        path = self.directory / "export.csv"
        path.write_text("anterior", encoding="utf-8")
        with patch.object(self.repository, "iterAll", side_effect=OSError):
            with self.assertRaises(OSError):
                exportCsv(self.repository, path)
        self.assertEqual(path.read_text(encoding="utf-8"), "anterior")
        with self.assertRaises(ValueError):
            exportCsv(self.repository, self.db.config.sqlitePath)


if __name__ == "__main__":
    unittest.main()
