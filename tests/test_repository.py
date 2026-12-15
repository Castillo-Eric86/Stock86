# Pruebas del repositorio de inventario (SQLite temporal).

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from inventory.config import Config
from inventory.db import Database
from inventory.models import Product
from inventory.repository import DuplicateError, InventoryRepository, NotFoundError


class RepositoryTest(unittest.TestCase):
    """Verifica las consultas y los cambios del inventario en SQLite."""

    def setUp(self) -> None:
        """Crea una base temporal con un inventario vacío."""
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        config = Config(backend="sqlite", sqlitePath=str(Path(self._tmp.name) / "test.db"))
        self.db = Database(config)
        self.db.initialize()
        self.repository = InventoryRepository(self.db, 1)

    def _create(
        self, name: str = "Arroz", price: float = 1.5, quantity: int = 10, **extra
    ) -> int:
        """Inserta un producto de prueba y devuelve su identificador."""
        return self.repository.create(
            Product(name=name, price=price, quantity=quantity, **extra), "tester"
        )

    def testCreateAndList(self) -> None:
        """Comprueba que el producto nuevo aparezca en el listado."""
        itemId = self._create()
        page = self.repository.listProducts()
        self.assertEqual(page.total, 1)
        row = page.rows[0]
        self.assertEqual(row["item_id"], itemId)
        self.assertEqual(row["name"], "Arroz")
        self.assertEqual(row["created_by"], "tester")

    def testSearch(self) -> None:
        """Busca por una parte del nombre y comprueba los casos sin resultados."""
        self._create(name="Arroz")
        self._create(name="Frijol")
        self.assertEqual(self.repository.listProducts(search="arr").total, 1)
        self.assertEqual(self.repository.listProducts(search="zzz").total, 0)

    def testPagination(self) -> None:
        """Verifica el total de páginas y las filas de la última página."""
        for index in range(25):
            self._create(name=f"Producto {index:02d}")
        first = self.repository.listProducts(page=1, perPage=10)
        self.assertEqual(first.total, 25)
        self.assertEqual(first.totalPages, 3)
        self.assertEqual(len(first.rows), 10)
        last = self.repository.listProducts(page=3, perPage=10)
        self.assertEqual(len(last.rows), 5)

    def testSorting(self) -> None:
        """Ordena por nombre y revisa la posición de cada producto."""
        self._create(name="B")
        self._create(name="A")
        rows = self.repository.listProducts(sortBy="name", descending=False).rows
        self.assertEqual([row["name"] for row in rows], ["A", "B"])

    def testUpdate(self) -> None:
        """Confirma que se guarden los cambios y el autor de la edición."""
        itemId = self._create()
        updated = Product(itemId=itemId, name="Arroz integral", price=2.25, quantity=4)
        self.repository.update(itemId, updated, "tester")
        row = self.repository.getById(itemId)
        self.assertEqual(row["name"], "Arroz integral")
        self.assertEqual(row["price"], 2.25)
        self.assertEqual(row["updated_by"], "tester")

    def testUpdateMissing(self) -> None:
        """Rechaza la edición de un producto inexistente."""
        with self.assertRaises(NotFoundError):
            self.repository.update(999, Product(name="X", price=1, quantity=1), "tester")

    def testDelete(self) -> None:
        """Verifica que el producto se quite una sola vez."""
        itemId = self._create()
        self.repository.delete(itemId, "tester")
        self.assertEqual(self.repository.listProducts().total, 0)
        with self.assertRaises(NotFoundError):
            self.repository.delete(itemId, "tester")

    def testDuplicateBarcode(self) -> None:
        """Impide repetir un código de barras dentro de la cuenta."""
        self._create(barcode="123456")
        with self.assertRaises(DuplicateError):
            self._create(name="Otro", barcode="123456")

    def testLowStock(self) -> None:
        """Comprueba el filtro de productos que necesitan reposición."""
        self._create(name="Escaso", quantity=3, minStock=5)
        self._create(name="Suficiente", quantity=10, minStock=5)
        page = self.repository.listProducts(onlyLowStock=True)
        self.assertEqual(page.total, 1)
        self.assertEqual(page.rows[0]["name"], "Escaso")

    def testStockStatusFilter(self) -> None:
        """Distingue productos agotados, con stock bajo y disponibles."""
        self._create(name="Agotado", quantity=0)
        self._create(name="Bajo", quantity=3, minStock=5)
        self._create(name="Normal", quantity=10, minStock=5)
        self.assertEqual(self.repository.listProducts(stockStatus="out").total, 1)
        self.assertEqual(self.repository.listProducts(stockStatus="low").total, 1)
        self.assertEqual(self.repository.listProducts(stockStatus="ok").total, 1)

    def testPriceFilter(self) -> None:
        """Comprueba los límites inferior y superior del precio."""
        self._create(name="Barato", price=1.0)
        self._create(name="Medio", price=5.0)
        self._create(name="Caro", price=10.0)
        self.assertEqual(self.repository.listProducts(minPrice=5, maxPrice=10).total, 2)
        self.assertEqual(self.repository.listProducts(maxPrice=1).total, 1)

    def testStatistics(self) -> None:
        """Verifica los totales de productos, unidades e importe."""
        self._create(price=1.5, quantity=10)
        self._create(name="Frijol", price=2.0, quantity=3)
        stats = self.repository.getStatistics()
        self.assertEqual(stats["products"], 2)
        self.assertEqual(stats["units"], 13)
        self.assertAlmostEqual(stats["value"], 21.0)

    def testCategories(self) -> None:
        """Comprueba que las categorías se ordenen sin repetirse."""
        self._create(name="A", category="Lácteos")
        self._create(name="B", category="Lácteos")
        self._create(name="C", category="Bebidas")
        self.assertEqual(self.repository.listCategories(), ["Bebidas", "Lácteos"])

    def testValueByCategory(self) -> None:
        """Verifica el valor acumulado del inventario por categoría."""
        self._create(name="A", price=1.0, quantity=2, category="Bebidas")
        self._create(name="B", price=3.0, quantity=4, category="Bebidas")
        self._create(name="C", price=2.0, quantity=1, category="Lácteos")
        data = dict(self.repository.getValueByCategory())
        self.assertAlmostEqual(data["Bebidas"], 14.0)
        self.assertAlmostEqual(data["Lácteos"], 2.0)

    def testAudit(self) -> None:
        """Revisa el historial de altas, modificaciones y bajas."""
        itemId = self._create()
        self.repository.update(itemId, Product(name="Arroz", price=2, quantity=5), "tester")
        self.repository.delete(itemId, "tester")
        actions = [row["action"] for row in self.repository.listAudit()]
        self.assertEqual(actions, ["DELETE", "UPDATE", "CREATE"])

    def testEachUserHasOwnInventory(self) -> None:
        """Impide que otra cuenta consulte o borre un producto ajeno."""
        other = InventoryRepository(self.db, 2)
        mine = self._create(name="Mío")
        other.create(Product(name="Ajeno", price=1, quantity=1), "otro")

        self.assertEqual(self.repository.listProducts().total, 1)
        self.assertEqual(other.listProducts().total, 1)
        self.assertEqual(self.repository.listProducts().rows[0]["name"], "Mío")
        self.assertEqual(other.listProducts().rows[0]["name"], "Ajeno")

        # Un usuario no puede leer ni modificar productos de otro.
        self.assertIsNone(other.getById(mine))
        with self.assertRaises(NotFoundError):
            other.delete(mine, "otro")
        self.assertEqual(self.repository.getStatistics()["products"], 1)
        self.assertEqual(other.getStatistics()["products"], 1)

    def testSearchTreatsPercentAndUnderscoreAsText(self):
        """Comprueba que los símbolos se busquen como texto literal."""
        self._create(name="Cacao 70%")
        self._create(name="Arroz_A")
        self._create(name="Azúcar!")
        for char in "%_!":
            self.assertEqual(self.repository.listProducts(search=char).total, 1)

    def testBatchFailureRollsBackOtherRowsAndAudit(self):
        """Revierte el lote y su historial si falla una operación interna."""
        from unittest.mock import patch

        with patch.object(self.repository, "_logAudit", side_effect=[None, RuntimeError]):
            with self.assertRaises(RuntimeError):
                self.repository.createMany([Product("A", 1, 1), Product("B", 1, 1)], "demo")
        self.assertEqual(self.repository.listAll(), [])
        self.assertEqual(self.repository.listAudit(), [])

    def testCountIncludesAllLowAndDepletedProducts(self):
        """Verifica los totales de reposición cuando hay más de cien productos."""
        self.repository.createMany([Product("A", 1, 1)] * 103, "demo")
        self._create(quantity=0)
        self._create(quantity=60)
        stats = self.repository.getStatistics()
        self.assertEqual(stats["low"], 103)
        self.assertEqual(stats["out"], 1)
        self.assertEqual(self.repository.listProducts(onlyLowStock=True).total, 104)


if __name__ == "__main__":
    unittest.main()
