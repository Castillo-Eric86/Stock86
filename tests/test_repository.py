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
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        config = Config(
            backend="sqlite", sqlitePath=str(Path(self._tmp.name) / "test.db")
        )
        self.db = Database(config)
        self.db.initialize()
        self.repository = InventoryRepository(self.db, 1)

    def _create(
        self, name: str = "Arroz", price: float = 1.5, quantity: int = 10, **extra
    ) -> int:
        return self.repository.create(
            Product(name=name, price=price, quantity=quantity, **extra), "tester"
        )

    def testCreateAndList(self) -> None:
        itemId = self._create()
        page = self.repository.listProducts()
        self.assertEqual(page.total, 1)
        row = page.rows[0]
        self.assertEqual(row["item_id"], itemId)
        self.assertEqual(row["name"], "Arroz")
        self.assertEqual(row["created_by"], "tester")

    def testSearch(self) -> None:
        self._create(name="Arroz")
        self._create(name="Frijol")
        self.assertEqual(self.repository.listProducts(search="arr").total, 1)
        self.assertEqual(self.repository.listProducts(search="zzz").total, 0)

    def testPagination(self) -> None:
        for index in range(25):
            self._create(name=f"Producto {index:02d}")
        first = self.repository.listProducts(page=1, perPage=10)
        self.assertEqual(first.total, 25)
        self.assertEqual(first.totalPages, 3)
        self.assertEqual(len(first.rows), 10)
        last = self.repository.listProducts(page=3, perPage=10)
        self.assertEqual(len(last.rows), 5)

    def testSorting(self) -> None:
        self._create(name="B")
        self._create(name="A")
        rows = self.repository.listProducts(sortBy="name", descending=False).rows
        self.assertEqual([row["name"] for row in rows], ["A", "B"])

    def testUpdate(self) -> None:
        itemId = self._create()
        updated = Product(
            itemId=itemId, name="Arroz integral", price=2.25, quantity=4
        )
        self.repository.update(itemId, updated, "tester")
        row = self.repository.getById(itemId)
        self.assertEqual(row["name"], "Arroz integral")
        self.assertEqual(row["price"], 2.25)
        self.assertEqual(row["updated_by"], "tester")

    def testUpdateMissing(self) -> None:
        with self.assertRaises(NotFoundError):
            self.repository.update(
                999, Product(name="X", price=1, quantity=1), "tester"
            )

    def testDelete(self) -> None:
        itemId = self._create()
        self.repository.delete(itemId, "tester")
        self.assertEqual(self.repository.listProducts().total, 0)
        with self.assertRaises(NotFoundError):
            self.repository.delete(itemId, "tester")

    def testDuplicateBarcode(self) -> None:
        self._create(barcode="123456")
        with self.assertRaises(DuplicateError):
            self._create(name="Otro", barcode="123456")

    def testLowStock(self) -> None:
        self._create(name="Escaso", quantity=3, minStock=5)
        self._create(name="Suficiente", quantity=10, minStock=5)
        page = self.repository.listProducts(onlyLowStock=True)
        self.assertEqual(page.total, 1)
        self.assertEqual(page.rows[0]["name"], "Escaso")

    def testStockStatusFilter(self) -> None:
        self._create(name="Agotado", quantity=0)
        self._create(name="Bajo", quantity=3, minStock=5)
        self._create(name="Normal", quantity=10, minStock=5)
        self.assertEqual(self.repository.listProducts(stockStatus="out").total, 1)
        self.assertEqual(self.repository.listProducts(stockStatus="low").total, 1)
        self.assertEqual(self.repository.listProducts(stockStatus="ok").total, 1)

    def testPriceFilter(self) -> None:
        self._create(name="Barato", price=1.0)
        self._create(name="Medio", price=5.0)
        self._create(name="Caro", price=10.0)
        self.assertEqual(
            self.repository.listProducts(minPrice=5, maxPrice=10).total, 2
        )
        self.assertEqual(self.repository.listProducts(maxPrice=1).total, 1)

    def testStatistics(self) -> None:
        self._create(price=1.5, quantity=10)
        self._create(name="Frijol", price=2.0, quantity=3)
        stats = self.repository.getStatistics()
        self.assertEqual(stats["products"], 2)
        self.assertEqual(stats["units"], 13)
        self.assertAlmostEqual(stats["value"], 21.0)

    def testCategories(self) -> None:
        self._create(name="A", category="Lácteos")
        self._create(name="B", category="Lácteos")
        self._create(name="C", category="Bebidas")
        self.assertEqual(self.repository.listCategories(), ["Bebidas", "Lácteos"])

    def testValueByCategory(self) -> None:
        self._create(name="A", price=1.0, quantity=2, category="Bebidas")
        self._create(name="B", price=3.0, quantity=4, category="Bebidas")
        self._create(name="C", price=2.0, quantity=1, category="Lácteos")
        data = dict(self.repository.getValueByCategory())
        self.assertAlmostEqual(data["Bebidas"], 14.0)
        self.assertAlmostEqual(data["Lácteos"], 2.0)

    def testAudit(self) -> None:
        itemId = self._create()
        self.repository.update(
            itemId, Product(name="Arroz", price=2, quantity=5), "tester"
        )
        self.repository.delete(itemId, "tester")
        actions = [row["action"] for row in self.repository.listAudit()]
        self.assertEqual(actions, ["DELETE", "UPDATE", "CREATE"])

    def testEachUserHasOwnInventory(self) -> None:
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


if __name__ == "__main__":
    unittest.main()
