# Modelos de datos simples, sin dependencias de la interfaz ni de la base.

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any


# Un producto del inventario.
@dataclass(slots=True)
class Product:
    # Un producto del inventario.
    #
    #     Los nombres de los campos están en inglés, pero las columnas de la base
    #     siguen en español (nombre, precio, ...) para no romper las bases que ya
    #     existen. El repositorio se encarga de traducir entre ambos mundos.
    #

    name: str
    price: float
    quantity: int
    category: str = "General"
    minStock: int = 5
    barcode: str | None = None
    itemId: int | None = None


# Usuario que puede iniciar sesión en la aplicación.
@dataclass(slots=True)
class User:
    # Usuario que puede iniciar sesión en la aplicación.

    id: int
    username: str
    # En la base se guarda 'admin' u 'operador' (valor histórico).
    role: str = "operador"
    active: bool = True

    # True si la cuenta tiene permisos de administración.
    @property
    def isAdmin(self) -> bool:
        return self.role == "admin"


# Resultado paginado de una consulta al inventario.
@dataclass(slots=True)
class Page:
    # Resultado paginado de una consulta al inventario.

    rows: Sequence[Any]
    total: int
    page: int
    perPage: int

    # Cantidad de páginas, con un mínimo de una.
    @property
    def totalPages(self) -> int:
        # Cantidad de páginas, con un mínimo de una para no dividir por cero.
        if self.perPage <= 0:
            return 1
        return max(1, math.ceil(self.total / self.perPage))
