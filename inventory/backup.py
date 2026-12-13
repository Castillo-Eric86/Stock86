# Respaldos automáticos de la base SQLite.

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from .config import Config
from .db import Database


def createBackup(db: Database, config: Config) -> Path | None:
    # Copia la base SQLite a backups/. Devuelve None si no aplica.
    #
    #     Se usa la API de backup de SQLite (no una copia de archivo) porque
    #     contempla correctamente el modo WAL y las escrituras concurrentes.
    #
    if db.backend != "sqlite":
        return None
    source = Path(config.sqlitePath)
    if not source.exists():
        return None

    targetDir = Path(config.backupDir)
    targetDir.mkdir(parents=True, exist_ok=True)
    target = targetDir / f"{source.stem}-{datetime.now():%Y%m%d-%H%M%S}.db"

    sourceConnection = sqlite3.connect(source)
    targetConnection = sqlite3.connect(target)
    try:
        with targetConnection:
            sourceConnection.backup(targetConnection)
    finally:
        targetConnection.close()
        sourceConnection.close()

    _pruneBackups(targetDir, source.stem, config.backupKeep)
    return target


def _pruneBackups(directory: Path, prefix: str, keep: int) -> None:
    # Borra los respaldos más viejos para no llenar el disco.
    if keep <= 0:
        return
    files = sorted(directory.glob(f"{prefix}-*.db"), reverse=True)
    for old in files[keep:]:
        old.unlink(missing_ok=True)
