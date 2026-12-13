# Autenticación de usuarios con contraseñas derivadas (PBKDF2-SHA256).

from __future__ import annotations

import hashlib
import hmac
import os
import secrets

from . import nowStr
from .db import Database
from .i18n import tr
from .models import User

# Cantidad de iteraciones del derivado: más iteraciones = más lento de
# adivinar por fuerza bruta. 200k es un valor razonable hoy en día.
iterations = 200_000
minPasswordLength = 4

# Alfabeto sin caracteres ambiguos (0/O, 1/l/I) para dictar la clave inicial.
_passwordAlphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"


# Genera una contraseña aleatoria y segura para el primer administrador.
def _generatePassword(length: int = 16) -> str:
    # Contraseña aleatoria criptográficamente segura para el primer admin.
    return "".join(secrets.choice(_passwordAlphabet) for _ in range(length))


class AuthError(Exception):
    # Error de validación al gestionar usuarios.
    pass


class DuplicateUserError(AuthError):
    # Ya existe un usuario con ese nombre.
    pass


# Inicio de sesión y administración de cuentas.
class AuthService:
    # Inicio de sesión y administración de cuentas.

    # Guarda la base que usará el servicio.
    def __init__(self, db: Database):
        self.db = db

    # Deriva la contraseña con PBKDF2-SHA256 y la devuelve en hexadecimal.
    @staticmethod
    def _derive(password: str, salt: bytes) -> str:
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, iterations
        ).hex()

    @classmethod
    def _newHash(cls, password: str) -> tuple[str, str]:
        # Genera un salt aleatorio y devuelve (hash, salt) en hexadecimal.
        salt = os.urandom(16)
        return cls._derive(password, salt), salt.hex()

    # ------------------------------------------------------------------
    def ensureInitialAdmin(self) -> str | None:
        # Crea el admin si no hay usuarios. Devuelve la contraseña generada.
        #
        #         La clave se genera al azar (o se toma de INVENTORY_ADMIN_PASSWORD para
        #         instalaciones automatizadas) y se muestra una sola vez al arrancar.
        #
        with self.db.connection() as connection:
            total = connection.execute(
                "SELECT COUNT(*) AS total FROM usuarios"
            ).fetchone()["total"]
        if total:
            return None
        password = os.environ.get("INVENTORY_ADMIN_PASSWORD") or _generatePassword()
        self.createUser("admin", password, "admin")
        return password

    # Verifica usuario y contraseña; devuelve None si no coincide.
    def authenticate(self, username: str, password: str) -> User | None:
        # Verifica usuario y contraseña. Devuelve None si no coincide.
        username = username.strip()
        if not username or not password:
            return None
        with self.db.connection() as connection:
            row = connection.execute(
                "SELECT * FROM usuarios WHERE username = ?", (username,)
            ).fetchone()
        if row is None or not row["activo"]:
            return None
        expected = self._derive(password, bytes.fromhex(row["salt"]))
        # compare_digest evita filtrar información por el tiempo de respuesta.
        if not hmac.compare_digest(expected, row["password_hash"]):
            return None
        return User(
            id=row["id"],
            username=row["username"],
            role=row["rol"],
            active=bool(row["activo"]),
        )

    def createUser(self, username: str, password: str, role: str = "operador") -> int:
        # Crea una cuenta y devuelve su id.
        username = username.strip()
        if not username:
            raise AuthError(tr("El nombre de usuario no puede estar vacío."))
        if len(password) < minPasswordLength:
            raise AuthError(
                tr("La contraseña debe tener al menos {count} caracteres.").format(
                    count=minPasswordLength
                )
            )
        if role not in ("admin", "operador"):
            raise AuthError(tr("Rol inválido (usa 'admin' u 'operador')."))
        passwordHash, salt = self._newHash(password)
        try:
            with self.db.connection() as connection:
                if self.db.backend == "sqlite":
                    cursor = connection.execute(
                        "INSERT INTO usuarios (username, password_hash, salt, rol, creado_en) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (username, passwordHash, salt, role, nowStr()),
                    )
                    return int(cursor.lastrowid)
                cursor = connection.execute(
                    "INSERT INTO usuarios (username, password_hash, salt, rol, creado_en) "
                    "VALUES (?, ?, ?, ?, ?) RETURNING id",
                    (username, passwordHash, salt, role, nowStr()),
                )
                return int(cursor.fetchone()["id"])
        except Exception as exc:
            message = str(exc).lower()
            if "unique" in message or "duplicate" in message:
                raise DuplicateUserError(
                    tr("El usuario {name} ya existe.").format(name=repr(username))
                ) from exc
            raise

    # Devuelve todas las cuentas ordenadas por nombre.
    def listUsers(self) -> list[User]:
        with self.db.connection() as connection:
            rows = connection.execute(
                "SELECT id, username, rol, activo FROM usuarios ORDER BY username"
            ).fetchall()
        return [
            User(
                id=row["id"],
                username=row["username"],
                role=row["rol"],
                active=bool(row["activo"]),
            )
            for row in rows
        ]

    # Actualiza la contraseña de un usuario existente.
    def changePassword(self, username: str, newPassword: str) -> None:
        if len(newPassword) < minPasswordLength:
            raise AuthError(
                tr("La contraseña debe tener al menos {count} caracteres.").format(
                    count=minPasswordLength
                )
            )
        passwordHash, salt = self._newHash(newPassword)
        with self.db.connection() as connection:
            cursor = connection.execute(
                "UPDATE usuarios SET password_hash = ?, salt = ? WHERE username = ?",
                (passwordHash, salt, username),
            )
            if cursor.rowcount == 0:
                raise AuthError(
                    tr("El usuario {name} no existe.").format(name=repr(username))
                )

    # Activa o desactiva una cuenta sin borrarla.
    def setActive(self, userId: int, active: bool) -> None:
        with self.db.connection() as connection:
            connection.execute(
                "UPDATE usuarios SET activo = ? WHERE id = ?",
                (1 if active else 0, userId),
            )
