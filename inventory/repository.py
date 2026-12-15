# Acceso a datos del inventario y registro de auditoría.

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Any, ClassVar

from . import nowStr
from .auth import AuthService
from .db import Connection, Database
from .i18n import tr
from .models import Page, Product

_INSERT_SQL = (
    "INSERT INTO inventario (nombre, precio, cantidad, categoria, stock_minimo, "
    "codigo_barras, creado_en, actualizado_en, creado_por, actualizado_por, "
    "usuario_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
)
_INSERT_RETURNING_SQL = _INSERT_SQL + " RETURNING item_id"


class DuplicateError(Exception):
    # El producto choca con una restricción UNIQUE (por ejemplo, código de barras).
    pass


class NotFoundError(Exception):
    # El producto ya no existe (pudo borrarlo otro usuario).
    pass


# Traducción entre las columnas de la base (español) y el resto del código
# (inglés). Si algún día se renombra el esquema, se toca solo este mapa.
_productFields = {
    "item_id": "item_id",
    "nombre": "name",
    "precio": "price",
    "cantidad": "quantity",
    "categoria": "category",
    "stock_minimo": "min_stock",
    "codigo_barras": "barcode",
    "creado_en": "created_at",
    "actualizado_en": "updated_at",
    "creado_por": "created_by",
    "actualizado_por": "updated_by",
}

_auditFields = {
    "id": "id",
    "usuario": "username",
    "accion": "action",
    "entidad": "entity",
    "entidad_id": "entity_id",
    "detalle": "detail",
    "fecha": "created_at",
}


# Convierte una fila con columnas en español a claves en inglés.
def _translateRow(row: Any, fields: dict[str, str]) -> dict[str, Any]:
    # Convierte una fila con columnas en español a un dict con claves en inglés.
    return {english: row[spanish] for spanish, english in fields.items()}


# Consultas y escrituras del inventario sobre la base configurada.
class InventoryRepository:
    # Consultas y escrituras del inventario sobre la base configurada.

    # Claves de orden que manda la interfaz -> columnas reales de la tabla.
    sortColumns: ClassVar[dict[str, str]] = {
        "id": "item_id",
        "name": "nombre",
        "category": "categoria",
        "price": "precio",
        "quantity": "cantidad",
        "min_stock": "stock_minimo",
        "status": "CASE WHEN cantidad = 0 THEN 0 WHEN cantidad <= stock_minimo THEN 1 ELSE 2 END",
        "barcode": "codigo_barras",
        "updated": "actualizado_en",
    }

    # Guarda la base y el usuario dueño de los datos que se consultan.
    def __init__(self, db: Database, userId: int, session: AuthService | None = None):
        self.db = db
        self.userId = int(userId)
        self.session = session

    @contextmanager
    def _connection(self) -> Iterator[Connection]:
        """Valida la sesión vinculada al inventario antes de consultar o modificar sus datos."""
        with self.db.connection() as connection:
            if self.session is not None:
                self.session.requireActive(connection, self.userId)
            yield connection

    # ---------------------------------------------------------- lectura
    def listProducts(
        self,
        search: str = "",
        category: str | None = None,
        page: int = 1,
        perPage: int = 50,
        sortBy: str = "id",
        descending: bool = True,
        onlyLowStock: bool = False,
        stockStatus: str | None = None,
        minPrice: float | None = None,
        maxPrice: float | None = None,
    ) -> Page:
        # Lista productos paginados y filtrados.
        #
        #         Los filtros se arman en SQL (no en Python) para que la base haga el
        #         trabajo y la interfaz solo reciba la página que va a mostrar.
        #
        whereSql, params = self._buildFilters(
            search, category, onlyLowStock, stockStatus, minPrice, maxPrice
        )
        column = self.sortColumns.get(sortBy, "item_id")
        direction = "DESC" if descending else "ASC"
        offset = (page - 1) * perPage
        with self._connection() as connection:
            total = connection.execute(
                f"SELECT COUNT(*) AS total FROM inventario{whereSql}", params
            ).fetchone()["total"]
            rows = connection.execute(
                f"SELECT * FROM inventario{whereSql} "
                f"ORDER BY {column} {direction}, item_id DESC LIMIT ? OFFSET ?",
                [*params, perPage, offset],
            ).fetchall()
        return Page(
            rows=[_translateRow(row, _productFields) for row in rows],
            total=int(total),
            page=page,
            perPage=perPage,
        )

    # Todos los productos filtrados, sin paginar.
    def listAll(
        self,
        search: str = "",
        category: str | None = None,
        stockStatus: str | None = None,
        minPrice: float | None = None,
        maxPrice: float | None = None,
    ) -> list[dict[str, Any]]:
        # Todos los productos filtrados, sin paginar (para pruebas o usos cortos).
        return list(self.iterAll(search, category, stockStatus, minPrice, maxPrice))

    # Recorre los productos filtrados sin cargarlos en memoria.
    def iterAll(
        self,
        search: str = "",
        category: str | None = None,
        stockStatus: str | None = None,
        minPrice: float | None = None,
        maxPrice: float | None = None,
    ) -> Iterator[dict[str, Any]]:
        # Recorre los productos filtrados sin cargarlos todos en memoria.
        #
        #         Pensado para exportar inventarios grandes en equipos con poca RAM:
        #         el cursor de la base se consume de a una fila y la conexión se cierra
        #         cuando el generador termina.
        #
        whereSql, params = self._buildFilters(
            search, category, False, stockStatus, minPrice, maxPrice
        )
        with self._connection() as connection:
            cursor = connection.execute(
                f"SELECT * FROM inventario{whereSql} ORDER BY item_id DESC", params
            )
            for row in cursor:
                yield _translateRow(row, _productFields)

    # Devuelve un producto del usuario por id, o None si no existe.
    def getById(self, itemId: int) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM inventario WHERE item_id = ? AND usuario_id = ?",
                (itemId, self.userId),
            ).fetchone()
        return _translateRow(row, _productFields) if row is not None else None

    # Categorías distintas que ya se usan en el inventario del usuario.
    def listCategories(self) -> list[str]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT DISTINCT categoria FROM inventario "
                "WHERE usuario_id = ? AND categoria <> '' ORDER BY categoria",
                (self.userId,),
            ).fetchall()
        return [row["categoria"] for row in rows]

    # Totales de productos, unidades y valor del inventario del usuario.
    def getStatistics(self) -> dict[str, float]:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS products, COALESCE(SUM(cantidad), 0) AS units, "
                "COALESCE(SUM(precio * cantidad), 0) AS value, "
                "COUNT(CASE WHEN cantidad > 0 AND cantidad <= stock_minimo THEN 1 END) AS low, "
                "COUNT(CASE WHEN cantidad = 0 THEN 1 END) AS depleted FROM inventario "
                "WHERE usuario_id = ?",
                (self.userId,),
            ).fetchone()
        return {
            "products": int(row["products"]),
            "units": int(row["units"]),
            "value": float(row["value"]),
            "low": int(row["low"]),
            "out": int(row["depleted"]),
        }

    # Valor total agrupado por categoría, de mayor a menor.
    def getValueByCategory(self) -> list[tuple[str, float]]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT categoria, COALESCE(SUM(precio * cantidad), 0) AS valor "
                "FROM inventario WHERE usuario_id = ? "
                "GROUP BY categoria ORDER BY valor DESC",
                (self.userId,),
            ).fetchall()
        return [(row["categoria"], float(row["valor"])) for row in rows]

    # Últimos movimientos del usuario registrados en la auditoría.
    def listAudit(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM auditoria WHERE usuario_id = ? "
                "ORDER BY id DESC LIMIT ?",
                (self.userId, limit),
            ).fetchall()
        return [_translateRow(row, _auditFields) for row in rows]

    def _buildFilters(
        self,
        search: str,
        category: str | None,
        onlyLowStock: bool,
        stockStatus: str | None = None,
        minPrice: float | None = None,
        maxPrice: float | None = None,
    ) -> tuple[str, list[Any]]:
        # Arma la cláusula WHERE con parámetros (nunca concatena valores).
        # El filtro por dueño va siempre primero: cada usuario ve solo su tabla.
        where: list[str] = ["usuario_id = ?"]
        params: list[Any] = [self.userId]
        search = (search or "").strip()
        if search:
            operator = "ILIKE" if self.db.backend == "postgres" else "LIKE"
            literal = search.replace("!", "!!").replace("%", "!%").replace("_", "!_")
            term = f"%{literal}%"
            where.append(
                f"(nombre {operator} ? ESCAPE '!' OR categoria {operator} ? ESCAPE '!' "
                f"OR COALESCE(codigo_barras, '') {operator} ? ESCAPE '!')"
            )
            params.extend([term, term, term])
        if category:
            where.append("categoria = ?")
            params.append(category)
        if onlyLowStock:
            where.append("cantidad <= stock_minimo")
        elif stockStatus == "low":
            # "Bajo" no incluye agotados: eso tiene su propio filtro.
            where.append("cantidad > 0 AND cantidad <= stock_minimo")
        elif stockStatus == "out":
            where.append("cantidad = 0")
        elif stockStatus == "ok":
            where.append("cantidad > stock_minimo")
        if minPrice is not None:
            where.append("precio >= ?")
            params.append(minPrice)
        if maxPrice is not None:
            where.append("precio <= ?")
            params.append(maxPrice)
        return ((" WHERE " + " AND ".join(where)) if where else ""), params

    # --------------------------------------------------------- escritura
    def create(self, product: Product, username: str) -> int:
        # Inserta un producto y deja registro en la auditoría.
        moment = nowStr()
        values = (
            product.name,
            product.price,
            product.quantity,
            product.category,
            product.minStock,
            product.barcode,
            moment,
            moment,
            username,
            username,
            self.userId,
        )
        with self._connection() as connection:
            try:
                if self.db.backend == "sqlite":
                    # SQLite puede ser viejo y no soportar RETURNING.
                    cursor = connection.execute(_INSERT_SQL, values)
                    itemId = int(cursor.lastrowid)
                else:
                    cursor = connection.execute(_INSERT_RETURNING_SQL, values)
                    itemId = int(cursor.fetchone()["item_id"])
            except Exception as exc:
                self._translateError(exc)
            self._logAudit(
                connection,
                username,
                "CREATE",
                "inventory",
                itemId,
                f"{product.name} (qty {product.quantity})",
            )
            return itemId

    def createMany(
        self, products: Sequence[Product], username: str
    ) -> tuple[int, list[tuple[int, str]]]:
        # Inserta varios productos en una sola transacción.
        #
        #         Cada fila va dentro de un SAVEPOINT: si una falla (por ejemplo, por un
        #         código de barras repetido) se revierte solo esa y se sigue con las
        #         demás. Devuelve (insertados, [(posición, mensaje), ...]).
        #
        inserted = 0
        errors: list[tuple[int, str]] = []
        moment = nowStr()
        with self._connection() as connection:
            # Sin BEGIN, SQLite confirma cada SAVEPOINT al liberarlo.
            if self.db.backend == "sqlite":
                connection.execute("BEGIN")
            for position, product in enumerate(products, start=1):
                values = (
                    product.name,
                    product.price,
                    product.quantity,
                    product.category,
                    product.minStock,
                    product.barcode,
                    moment,
                    moment,
                    username,
                    username,
                    self.userId,
                )
                connection.execute("SAVEPOINT fila")
                try:
                    if self.db.backend == "sqlite":
                        cursor = connection.execute(_INSERT_SQL, values)
                        itemId = int(cursor.lastrowid)
                    else:
                        cursor = connection.execute(_INSERT_RETURNING_SQL, values)
                        itemId = int(cursor.fetchone()["item_id"])
                    self._logAudit(
                        connection,
                        username,
                        "CREATE",
                        "inventory",
                        itemId,
                        f"{product.name} (qty {product.quantity})",
                    )
                    connection.execute("RELEASE fila")
                    inserted += 1
                except Exception as exc:
                    # En PostgreSQL un error deja la transacción abortada;
                    # volver al savepoint la deja utilizable otra vez.
                    connection.execute("ROLLBACK TO fila")
                    connection.execute("RELEASE fila")
                    try:
                        self._translateError(exc)
                    except DuplicateError as duplicate:
                        errors.append((position, str(duplicate)))
        return inserted, errors

    # Modifica un producto existente y deja registro en la auditoría.
    def update(self, itemId: int, product: Product, username: str) -> None:
        with self._connection() as connection:
            try:
                cursor = connection.execute(
                    "UPDATE inventario SET nombre = ?, precio = ?, cantidad = ?, "
                    "categoria = ?, stock_minimo = ?, codigo_barras = ?, "
                    "actualizado_en = ?, actualizado_por = ? "
                    "WHERE item_id = ? AND usuario_id = ?",
                    (
                        product.name,
                        product.price,
                        product.quantity,
                        product.category,
                        product.minStock,
                        product.barcode,
                        nowStr(),
                        username,
                        itemId,
                        self.userId,
                    ),
                )
            except Exception as exc:
                self._translateError(exc)
            if cursor.rowcount == 0:
                raise NotFoundError(
                    tr("El producto #{id} ya no existe.").format(id=itemId)
                )
            self._logAudit(
                connection, username, "UPDATE", "inventory", itemId, product.name
            )

    # Elimina un producto y deja registro en la auditoría.
    def delete(self, itemId: int, username: str) -> None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT nombre FROM inventario WHERE item_id = ? AND usuario_id = ?",
                (itemId, self.userId),
            ).fetchone()
            cursor = connection.execute(
                "DELETE FROM inventario WHERE item_id = ? AND usuario_id = ?",
                (itemId, self.userId),
            )
            if cursor.rowcount == 0:
                raise NotFoundError(
                    tr("El producto #{id} ya no existe.").format(id=itemId)
                )
            self._logAudit(
                connection,
                username,
                "DELETE",
                "inventory",
                itemId,
                row["nombre"] if row else "",
            )

    # Guarda el cambio en la tabla de auditoría (misma transacción).
    def _logAudit(
        self,
        connection,
        username: str,
        action: str,
        entity: str,
        entityId: int | None = None,
        detail: str | None = None,
    ) -> None:
        connection.execute(
            "INSERT INTO auditoria (usuario, usuario_id, accion, entidad, "
            "entidad_id, detalle, fecha) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (username, self.userId, action, entity, entityId, detail, nowStr()),
        )

    @staticmethod
    def _translateError(exc: Exception) -> None:
        # Convierte errores de unicidad de ambos motores en DuplicateError.
        message = str(exc).lower()
        if getattr(exc, "sqlstate", None) == "23505" or "unique" in message or "duplicate" in message:
            raise DuplicateError(
                tr("Ya existe un producto con ese código de barras.")
            ) from exc
        raise exc
