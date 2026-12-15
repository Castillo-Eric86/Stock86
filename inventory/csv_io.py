# Importación y exportación del inventario en CSV.

from __future__ import annotations

import csv
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .files import atomicWriter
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
_formulaPrefixes = ("=", "+", "-", "@", "＝", "＋", "－", "＠")


def _toNumber(value: str, *, integer: bool = False) -> int | float:
    """Interpreta los separadores decimales y valida los límites de precios y cantidades."""
    text = value.strip().removeprefix("$").strip()
    if "," in text and "." in text:
        # Admitir tanto 1.234,56 como 1,234.56.
        thousands = "." if text.rfind(",") > text.rfind(".") else ","
        whole, fraction = text.rsplit("," if thousands == "." else ".", 1)
        if not re.fullmatch(r"[0-9]{1,3}(?:" + re.escape(thousands) + r"[0-9]{3})+", whole):
            raise ValueError(tr("número inválido"))
        text = whole.replace(thousands, "") + "." + fraction
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:[.,][0-9]*)?|[.,][0-9]+)", text):
        raise ValueError(tr("número inválido"))
    try:
        number = Decimal(text.replace(",", "."))
    except InvalidOperation:
        raise ValueError(tr("número inválido")) from None
    if not number.is_finite() or not 0 <= number <= 1_000_000_000:
        raise ValueError(tr("número fuera de rango"))
    if integer:
        if number != number.to_integral_value():
            raise ValueError(tr("la cantidad y el stock mínimo deben ser enteros"))
        return int(number)
    if number != number.quantize(Decimal("0.01")):
        raise ValueError(tr("el precio admite hasta dos decimales"))
    return float(number)


def _safeCell(value):
    """Agrega un apóstrofo si la planilla podría interpretar el texto como una fórmula."""
    if isinstance(value, str) and (
        value.startswith(("\t", "\r", "\n"))
        or value.lstrip().lstrip("\ufeff").lstrip().startswith(_formulaPrefixes)
    ):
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
    path = Path(path)
    if path.suffix.lower() != ".csv":
        raise ValueError(tr("Guarda el archivo con la extensión .csv."))
    if (
        repository.db.backend == "sqlite"
        and path.resolve() == Path(repository.db.config.sqlitePath).resolve()
    ):
        raise ValueError(tr("Elige un archivo diferente de la base de datos."))
    # Una exportación interrumpida no debe truncar el archivo anterior.
    with atomicWriter(path, newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";", quoting=csv.QUOTE_ALL)
        writer.writerow(exportColumns)
        for row in repository.iterAll(
            search=search,
            category=category,
            stockStatus=stockStatus,
            minPrice=minPrice,
            maxPrice=maxPrice,
        ):
            writer.writerow([_safeCell(row[key]) for key in exportColumns])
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
        header = file.readline(4096)
        file.seek(0)
        delimiter = ";" if ";" in header else ","
        reader = csv.reader(file, delimiter=delimiter, strict=True)
        keys = [cell.strip().lower() for cell in next(reader, [])]
        keys = [headerAliases.get(key, key) for key in keys]
        if "name" not in keys or len(set(keys)) != len(keys):
            raise ValueError(
                tr(
                    "Revisa los encabezados del CSV. Se requiere nombre o name y columnas sin repetir."
                )
            )

        for row in reader:
            if not row:
                continue
            lineNumber = reader.line_num
            try:
                if len(row) != len(keys) or any("\x00" in cell for cell in row):
                    raise ValueError(tr("fila inválida o cantidad de columnas incorrecta"))
                data = {key: cell.strip() for key, cell in zip(keys, row, strict=True)}
                if not data["name"]:
                    raise ValueError(tr("falta el nombre"))
                products.append(
                    Product(
                        name=data["name"],
                        price=_toNumber(data.get("price") or "0"),
                        quantity=_toNumber(data.get("quantity") or "0", integer=True),
                        category=data.get("category") or "General",
                        minStock=_toNumber(data.get("min_stock") or "5", integer=True),
                        barcode=data.get("barcode") or None,
                    )
                )
                lineNumbers.append(lineNumber)
            except ValueError as exc:
                errors.append((lineNumber, str(exc)))

    imported, batchErrors = repository.createMany(products, username)
    for position, message in batchErrors:
        errors.append((lineNumbers[position - 1], message))

    formatted = [
        tr("Línea {line}: {error}").format(line=line, error=message)
        for line, message in sorted(errors)
    ]
    return imported, formatted
