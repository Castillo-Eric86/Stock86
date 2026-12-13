# Importación y exportación del inventario en CSV.

from __future__ import annotations

import csv
from pathlib import Path

from .i18n import tr
from .models import Product
from .repository import InventoryRepository


exportColumns = [
    "item_id",
    "name",
    "category",
    "price",
    "quantity",
    "min_stock",
    "barcode",
    "updated_at",
]

# Se aceptan encabezados viejos en español para no romper CSVs ya exportados.
headerAliases = {
    "nombre": "name",
    "categoria": "category",
    "precio": "price",
    "cantidad": "quantity",
    "stock_minimo": "min_stock",
    "codigo_barras": "barcode",
    "actualizado_en": "updated_at",
}

# Excel interpreta como fórmula cualquier celda que empiece con estos signos.
_formulaPrefixes = ("=", "+", "-", "@")


def _toNumber(value) -> float:
    # Convierte '1.234,56' o '1234.56' a float; vacío vale 0.
    #
    #     Acepta cualquier tipo para que los valores por defecto numéricos
    #     (por ejemplo ``or 5``) no rompan la conversión.
    #
    text = str(value if value is not None else "").strip()
    text = text.replace("$", "").replace(" ", "")
    if not text:
        return 0.0
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        text = text.replace(",", ".")
    return float(text)


def _safeCell(value):
    # Neutraliza fórmulas para que Excel no ejecute un nombre de producto.
    if isinstance(value, str) and value.startswith(_formulaPrefixes):
        return "'" + value
    return value


def exportCsv(
    repository: InventoryRepository,
    path: str | Path,
    search: str = "",
    category: str | None = None,
    stockStatus: str | None = None,
    minPrice: float | None = None,
    maxPrice: float | None = None,
) -> int:
    # Exporta los productos filtrados de a uno y devuelve cuántos escribió.
    count = 0
    # utf-8-sig agrega la marca que Excel necesita para abrir bien los acentos.
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow(exportColumns)
        for row in repository.iterAll(
            search=search,
            category=category,
            stockStatus=stockStatus,
            minPrice=minPrice,
            maxPrice=maxPrice,
        ):
            writer.writerow(
                [
                    _safeCell("" if row[column] is None else row[column])
                    for column in exportColumns
                ]
            )
            count += 1
    return count


def importCsv(
    repository: InventoryRepository, path: str | Path, username: str
) -> tuple[int, list[str]]:
    # Importa productos desde un CSV. Devuelve (importados, errores).
    #
    #     Primero valida y parsea todas las filas; después inserta las válidas en
    #     una sola transacción, mucho más rápido que abrir una conexión por fila.
    #
    products: list[Product] = []
    lineNumbers: list[int] = []
    errors: list[tuple[int, str]] = []

    with open(path, newline="", encoding="utf-8-sig") as file:
        sample = file.read(4096)
        file.seek(0)
        delimiter = ";"
        try:
            # Detecta si el archivo usa ';' (Excel en español) o ','.
            delimiter = csv.Sniffer().sniff(sample, delimiters=",;").delimiter
        except csv.Error:
            pass

        reader = csv.DictReader(file, delimiter=delimiter)
        for lineNumber, row in enumerate(reader, start=2):
            data: dict[str, str] = {}
            for key, value in row.items():
                cleanKey = (key or "").strip().lower()
                data[headerAliases.get(cleanKey, cleanKey)] = (value or "").strip()
            name = data.get("name", "")
            try:
                if not name:
                    raise ValueError(tr("falta el nombre"))
                products.append(
                    Product(
                        name=name,
                        price=_toNumber(data.get("price", "")),
                        quantity=int(_toNumber(data.get("quantity", "") or 0)),
                        category=data.get("category") or "General",
                        minStock=int(_toNumber(data.get("min_stock", "") or 5)),
                        barcode=data.get("barcode") or None,
                    )
                )
                lineNumbers.append(lineNumber)
            except Exception as exc:
                errors.append((lineNumber, str(exc)))

    imported, batchErrors = repository.createMany(products, username)
    for position, message in batchErrors:
        errors.append((lineNumbers[position - 1], message))

    formatted = [
        tr("Línea {line}: {error}").format(line=line, error=message)
        for line, message in sorted(errors)
    ]
    return imported, formatted
