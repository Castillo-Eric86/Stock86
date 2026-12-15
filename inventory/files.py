"""Escrituras de texto que preservan el archivo anterior si hay un error."""

import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TextIO


@contextmanager
def atomicWriter(
    path: Path, *, encoding: str, newline: str | None = None
) -> Iterator[TextIO]:
    """Reemplaza el archivo de destino solo cuando terminó de escribirse la copia temporal."""
    # El temporal se crea en el mismo volumen y con permisos privados.
    partial = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=path.parent,
            mode="w",
            suffix=".tmp",
            newline=newline,
            encoding=encoding,
            delete=False,
        ) as file:
            partial = Path(file.name)
            yield file
        partial.replace(path)
    finally:
        if partial is not None:
            partial.unlink(missing_ok=True)
