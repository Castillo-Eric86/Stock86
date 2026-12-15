"""Respaldos automáticos de la base SQLite."""

from __future__ import annotations

import re
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime
from pathlib import Path

from .config import Config
from .db import Database


def createBackup(db: Database, config: Config) -> Path | None:
    """Copia la base SQLite, incluidas las operaciones pendientes del registro WAL."""
    if db.backend != "sqlite":
        return None
    source = Path(config.sqlitePath)
    if not source.is_file():
        raise FileNotFoundError(source)

    directory = Path(config.backupDir)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    # Cada copia tiene un nombre exclusivo y solo se publica al terminar.
    with tempfile.NamedTemporaryFile(
        dir=directory, prefix=f"{source.stem}-{stamp}-", suffix=".tmp", delete=False
    ) as file:
        partial = Path(file.name)
    target = partial.with_suffix(".db")
    try:
        with closing(
            sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
        ) as src:
            with closing(sqlite3.connect(partial)) as dst:
                src.backup(dst)
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)

    _pruneBackups(directory, source.stem, config.backupKeep)
    return target


def _pruneBackups(directory: Path, prefix: str, keep: int) -> None:
    """Conserva las copias más recientes de esta base y respeta los demás archivos."""
    if keep <= 0:
        return
    # Reconocer también el formato anterior. Un archivo como data-ventas.db
    # puede ser otra base y nunca debe entrar en la rotación.
    pattern = re.compile(re.escape(prefix) + r"-\d{8}-\d{6}(?:-\d{6}-[a-z0-9_]+)?\.db")
    files = [
        path
        for path in directory.iterdir()
        if pattern.fullmatch(path.name) and not path.is_symlink() and path.is_file()
    ]
    for old in sorted(files, reverse=True)[keep:]:
        old.unlink(missing_ok=True)
