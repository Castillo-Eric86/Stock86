# Preferencias de cada usuario guardadas en la base.

from __future__ import annotations

import json
from typing import Any

from .db import Database


# Cada usuario guarda sus ajustes (tema, idioma, columnas, filtros, ...) en la
# base, así los recupera al volver a iniciar sesión desde cualquier equipo.
class PreferencesService:
    # Cada usuario guarda sus ajustes en la base y los recupera al iniciar sesión.

    # Guarda la base que usará el servicio.
    def __init__(self, db: Database):
        self.db = db

    # Devuelve el valor guardado de una clave, o el valor por defecto.
    def get(self, userId: int, key: str, default: Any = None) -> Any:
        with self.db.connection() as connection:
            row = connection.execute(
                "SELECT valor FROM preferencias_usuario WHERE usuario_id = ? AND clave = ?",
                (userId, key),
            ).fetchone()
        if row is None:
            return default
        try:
            return json.loads(row["valor"])
        except (TypeError, ValueError):
            return default

    # Guarda (o actualiza) una preferencia del usuario.
    def set(self, userId: int, key: str, value: Any) -> None:
        self.setMany(userId, {key: value})

    def setMany(self, userId: int, values: dict[str, Any]) -> None:
        """Guarda varios ajustes de una cuenta en una sola operación."""
        with self.db.connection() as connection:
            connection.executemany(
                "INSERT INTO preferencias_usuario (usuario_id, clave, valor) "
                "VALUES (?, ?, ?) ON CONFLICT (usuario_id, clave) "
                "DO UPDATE SET valor = excluded.valor",
                [
                    (userId, key, json.dumps(value, ensure_ascii=False))
                    for key, value in values.items()
                ],
            )

    # Devuelve todas las preferencias del usuario como diccionario.
    def all(self, userId: int) -> dict[str, Any]:
        with self.db.connection() as connection:
            rows = connection.execute(
                "SELECT clave, valor FROM preferencias_usuario WHERE usuario_id = ?",
                (userId,),
            ).fetchall()
        result: dict[str, Any] = {}
        for row in rows:
            try:
                result[row["clave"]] = json.loads(row["valor"])
            except (TypeError, ValueError):
                continue
        return result
