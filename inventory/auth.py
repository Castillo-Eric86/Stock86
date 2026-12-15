"""Autenticación y permisos de la sesión de escritorio."""

from __future__ import annotations

import hashlib
import hmac
import os
import time
import unicodedata
from collections.abc import Iterator
from contextlib import contextmanager

from . import nowStr
from .db import Connection, Database
from .i18n import tr
from .models import User

iterations = 600_000
_legacyIterations = 200_000
_hashPrefix = f"pbkdf2_sha256${iterations}$"
maxPasswordLength = 8

# La clave de cada pregunta se mantiene al cambiar el idioma de la interfaz.
recoveryQuestions = {
    "place": "¿Qué lugar te gustaría volver a visitar?",
    "story": "¿Qué personaje de un cuento recordás con cariño?",
    "song": "¿Qué canción te recuerda un momento especial?",
    "dish": "¿Qué comida te recuerda a tu infancia?",
    "word": "¿Qué palabra inventada elegiste para esta cuenta?",
}
Recovery = tuple[str, str]
_maxAttempts = 5
_pauseSeconds = 300


class AuthError(Exception):
    """Error de validación o de permisos al gestionar usuarios."""


class DuplicateUserError(AuthError):
    """Ya existe un usuario con ese nombre."""


class SessionExpired(AuthError):
    """La cuenta se desactivó o cambió su contraseña en otra sesión."""


class AuthService:
    """Gestiona el acceso, los permisos y la recuperación de las cuentas."""

    def __init__(self, db: Database):
        """Inicia una sesión sin identificar hasta que se valide una cuenta."""
        self.db = db
        self._userId: int | None = None
        self._salt: str | None = None

    @staticmethod
    def _derive(password: str, salt: bytes, rounds: int) -> bytes:
        """Calcula la huella de una contraseña o respuesta con PBKDF2."""
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, rounds)

    @classmethod
    def _newHash(cls, password: str) -> tuple[str, str]:
        """Genera una sal aleatoria y devuelve la huella con su versión."""
        salt = os.urandom(16)
        return _hashPrefix + cls._derive(password, salt, iterations).hex(), salt.hex()

    @staticmethod
    def _validatePassword(password: str) -> None:
        """Valida las claves nuevas sin recortarlas ni afectar el inicio de sesión."""
        if not password.strip():
            raise AuthError(tr("La contraseña no puede estar vacía."))
        if len(password) > maxPasswordLength:
            raise AuthError(
                tr("La contraseña admite hasta {count} caracteres.").format(
                    count=maxPasswordLength
                )
            )

    @classmethod
    def confirmedPassword(cls, password: str, confirmation: str) -> str:
        """Comprueba que ambas claves coincidan, incluidos los espacios."""
        cls._validatePassword(password)
        if password != confirmation:
            raise AuthError(tr("Las contraseñas no coinciden."))
        return password

    @staticmethod
    def _validateRole(role: str) -> None:
        """Acepta únicamente los roles que reconoce la aplicación."""
        if role not in ("admin", "operador"):
            raise AuthError(tr("Rol inválido (usa 'admin' u 'operador')."))

    def hasUsers(self) -> bool:
        """Indica si ya se completó el registro del primer administrador."""
        with self.db.connection() as connection:
            return (
                connection.execute("SELECT 1 FROM usuarios LIMIT 1").fetchone() is not None
            )

    def requireActive(self, connection: Connection, userId: int) -> None:
        """Comprueba que la sesión siga vigente y pertenezca al dueño del inventario."""
        # El salt se renueva al cambiar la contraseña, incluso si la cuenta
        # conserva su rol. Así se invalidan también las sesiones anteriores.
        if (
            userId != self._userId
            or connection.execute(
                "SELECT 1 FROM usuarios WHERE id = ? AND activo = 1 AND salt = ?",
                (userId, self._salt),
            ).fetchone()
            is None
        ):
            raise SessionExpired(tr("La sesión ya no es válida. Vuelve a iniciar sesión."))

    @contextmanager
    def _accounts(self, *, admin: bool, write: bool = True) -> Iterator[Connection]:
        """Controla los permisos y agrupa los cambios de cuentas en una transacción."""
        # Serializar el control y el cambio evita dos altas iniciales o que
        # dos administradores se desactiven mutuamente al mismo tiempo.
        with self.db.connection() as connection:
            if write:
                connection.execute(
                    "BEGIN IMMEDIATE"
                    if self.db.backend == "sqlite"
                    else "LOCK TABLE usuarios IN SHARE ROW EXCLUSIVE MODE"
                )
            if admin:
                row = connection.execute(
                    "SELECT id FROM usuarios WHERE id = ? AND rol = 'admin' AND activo = 1 AND salt = ?",
                    (self._userId, self._salt),
                ).fetchone()
                if row is None:
                    raise AuthError(tr("Se requiere una cuenta de administrador activa."))
            yield connection

    def requireAdmin(self) -> None:
        """Revisa los permisos actuales antes de una tarea administrativa."""
        with self._accounts(admin=True, write=False):
            pass

    def registerFirstAdmin(
        self, username: str, password: str, *, recovery: Recovery | None = None
    ) -> User:
        """Crea la primera cuenta y abre la sesión de administrador."""
        return self._create(username, password, "admin", first=True, recovery=recovery)

    def register(
        self, username: str, password: str, *, recovery: Recovery | None = None
    ) -> User:
        """Registra un operador desde el inicio si el registro está habilitado."""
        if not self.db.config.allowRegistration:
            raise AuthError(tr("El registro de cuentas está deshabilitado."))
        return self._create(username, password, "operador", signup=True, recovery=recovery)

    def createUser(
        self,
        username: str,
        password: str,
        role: str = "operador",
        *,
        recovery: Recovery | None = None,
    ) -> int:
        """Da de alta otra cuenta sin cambiar la sesión del administrador."""
        return self._create(username, password, role, recovery=recovery).id

    def _create(
        self,
        username: str,
        password: str,
        role: str,
        *,
        first: bool = False,
        signup: bool = False,
        recovery: Recovery | None = None,
    ) -> User:
        """Guarda la cuenta y la pregunta opcional en la misma transacción."""
        username = username.strip()
        if not username:
            raise AuthError(tr("El nombre de usuario no puede estar vacío."))
        self._validateRole(role)
        self._validatePassword(password)
        passwordHash, salt = self._newHash(password)
        with self._accounts(admin=not (first or signup)) as connection:
            if first or signup:
                exists = connection.execute("SELECT 1 FROM usuarios LIMIT 1").fetchone()
                if first and exists:
                    raise AuthError(tr("Ya hay usuarios registrados. Inicia sesión."))
                if signup and not exists:
                    raise AuthError(tr("Crea la cuenta de administrador para empezar."))
            sql = (
                "INSERT INTO usuarios (username, password_hash, salt, rol, creado_en) "
                "VALUES (?, ?, ?, ?, ?)"
            )
            if self.db.backend == "postgres":
                sql += " RETURNING id"
            try:
                cursor = connection.execute(
                    sql, (username, passwordHash, salt, role, nowStr())
                )
            except Exception as exc:
                if getattr(exc, "sqlstate", None) == "23505" or "UNIQUE" in str(exc):
                    raise DuplicateUserError(
                        tr("Ese nombre de usuario ya existe.")
                    ) from exc
                raise
            userId = int(
                cursor.lastrowid if self.db.backend == "sqlite" else cursor.fetchone()["id"]
            )
            if first:
                self.db.assignLegacyOwners(connection)
            if recovery is not None:
                self._saveRecovery(connection, userId, recovery)
        if first or signup:
            self._userId = userId
            self._salt = salt
        return User(userId, username, role)

    @classmethod
    def _matches(cls, value: str, stored: str, salt: str) -> bool:
        """Compara la huella sin aceptar parámetros arbitrarios de la base."""
        legacy = len(stored) == 64 and "$" not in stored
        if not legacy and not stored.startswith(_hashPrefix):
            return False
        try:
            saltBytes = bytes.fromhex(salt)
            digest = bytes.fromhex(stored.removeprefix(_hashPrefix))
        except ValueError:
            return False
        rounds = _legacyIterations if legacy else iterations
        return hmac.compare_digest(cls._derive(value, saltBytes, rounds), digest)

    def authenticate(self, username: str, password: str) -> User | None:
        """Valida una clave existente y actualiza las huellas del formato 0.2."""
        self._userId = None
        self._salt = None
        username = username.strip()
        if not username or not password:
            return None
        with self.db.connection() as connection:
            row = connection.execute(
                "SELECT * FROM usuarios WHERE username = ?", (username,)
            ).fetchone()
            if row is None or not row["activo"]:
                return None

            stored = row["password_hash"]
            if not self._matches(password, stored, row["salt"]):
                return None

            sessionSalt = row["salt"]
            if not stored.startswith(_hashPrefix):
                newHash, sessionSalt = self._newHash(password)
                # No pisar una contraseña que otro administrador acaba de cambiar.
                cursor = connection.execute(
                    "UPDATE usuarios SET password_hash = ?, salt = ? "
                    "WHERE id = ? AND password_hash = ? AND activo = 1",
                    (newHash, sessionSalt, row["id"], stored),
                )
                if cursor.rowcount != 1:
                    return None
        self._userId = row["id"]
        self._salt = sessionSalt
        return User(row["id"], row["username"], row["rol"])

    def listUsers(self) -> list[User]:
        """Devuelve al administrador las cuentas con su rol y estado actual."""
        with self._accounts(admin=True, write=False) as connection:
            rows = connection.execute(
                "SELECT id, username, rol, activo FROM usuarios ORDER BY username"
            ).fetchall()
        return [
            User(row["id"], row["username"], row["rol"], bool(row["activo"]))
            for row in rows
        ]

    def changePassword(self, username: str, newPassword: str) -> None:
        """Actualiza la clave e invalida las demás sesiones de esa cuenta."""
        self._validatePassword(newPassword)
        passwordHash, salt = self._newHash(newPassword)
        with self._accounts(admin=True) as connection:
            ownAccount = connection.execute(
                "SELECT 1 FROM usuarios WHERE id = ? AND username = ?",
                (self._userId, username),
            ).fetchone()
            cursor = connection.execute(
                "UPDATE usuarios SET password_hash = ?, salt = ? WHERE username = ?",
                (passwordHash, salt, username),
            )
            if cursor.rowcount == 0:
                raise AuthError(tr("El usuario indicado no existe."))
        if ownAccount:
            self._salt = salt

    def setActive(self, userId: int, active: bool) -> None:
        """Habilita o deshabilita otra cuenta sin borrar sus productos."""
        with self._accounts(admin=True) as connection:
            if userId == self._userId and not active:
                raise AuthError(tr("No puedes desactivar tu propio usuario."))
            cursor = connection.execute(
                "UPDATE usuarios SET activo = ? WHERE id = ?", (int(active), userId)
            )
            if cursor.rowcount == 0:
                raise AuthError(tr("El usuario indicado no existe."))

    def changeRole(self, userId: int, role: str) -> None:
        """Modifica los permisos de otra cuenta y conserva el acceso propio."""
        self._validateRole(role)
        with self._accounts(admin=True) as connection:
            if userId == self._userId:
                raise AuthError(tr("No puedes cambiar tu propio rol."))
            cursor = connection.execute(
                "UPDATE usuarios SET rol = ? WHERE id = ?", (role, userId)
            )
            if cursor.rowcount == 0:
                raise AuthError(tr("El usuario indicado no existe."))

    def _requireLocal(self) -> None:
        """Limita la recuperación a los usuarios de la base SQLite de esta PC."""
        if self.db.backend != "sqlite":
            raise AuthError(
                tr(
                    "La recuperación por pregunta solo está disponible en esta PC con SQLite."
                )
            )

    @staticmethod
    def _normalizeAnswer(answer: str) -> str:
        """Ignora mayúsculas y espacios de más, pero conserva los acentos."""
        return unicodedata.normalize("NFC", " ".join(answer.split()).casefold())

    def _saveRecovery(
        self, connection: Connection, userId: int, recovery: Recovery
    ) -> None:
        """Guarda la pregunta y una huella independiente de la respuesta."""
        self._requireLocal()
        question, answer = recovery
        answer = self._normalizeAnswer(answer)
        if question not in recoveryQuestions or not answer:
            raise AuthError(tr("Elegí una pregunta y escribí tu respuesta."))
        digest, salt = self._newHash(answer)
        connection.execute(
            "INSERT INTO recuperacion_local (usuario_id, pregunta, respuesta_hash, salt) "
            "VALUES (?, ?, ?, ?) ON CONFLICT (usuario_id) DO UPDATE SET "
            "pregunta = excluded.pregunta, respuesta_hash = excluded.respuesta_hash, "
            "salt = excluded.salt, fallos = 0, reintentar_en = 0",
            (userId, question, digest, salt),
        )

    def configureRecovery(self, password: str, recovery: Recovery | None) -> None:
        """Exige la clave actual para cambiar o quitar la pregunta de la propia cuenta."""
        self._requireLocal()
        with self._accounts(admin=False) as connection:
            if self._userId is None:
                raise SessionExpired(
                    tr("La sesión ya no es válida. Vuelve a iniciar sesión.")
                )
            self.requireActive(connection, self._userId)
            row = connection.execute(
                "SELECT password_hash, salt FROM usuarios WHERE id = ?", (self._userId,)
            ).fetchone()
            if not self._matches(password, row["password_hash"], row["salt"]):
                raise AuthError(tr("La contraseña actual es incorrecta."))
            if recovery is None:
                connection.execute(
                    "DELETE FROM recuperacion_local WHERE usuario_id = ?", (self._userId,)
                )
            else:
                self._saveRecovery(connection, self._userId, recovery)

    def localUsers(self) -> list[tuple[int, str]]:
        """Lista los nombres de las cuentas locales activas sin exponer sus datos."""
        self._requireLocal()
        with self.db.connection() as connection:
            rows = connection.execute(
                "SELECT id, username FROM usuarios WHERE activo = 1 ORDER BY username COLLATE NOCASE"
            )
            return [(row["id"], row["username"]) for row in rows]

    def recoveryQuestion(self, userId: int) -> str | None:
        """Busca la pregunta elegida para la cuenta local seleccionada."""
        self._requireLocal()
        with self.db.connection() as connection:
            row = connection.execute(
                "SELECT pregunta FROM recuperacion_local r JOIN usuarios u ON u.id = r.usuario_id "
                "WHERE u.id = ? AND u.activo = 1",
                (userId,),
            ).fetchone()
        return row["pregunta"] if row and row["pregunta"] in recoveryQuestions else None

    def resetWithAnswer(
        self, userId: int, answer: str, password: str, confirmation: str
    ) -> None:
        """Valida la respuesta y cambia la clave sin iniciar sesión ni mostrar la anterior."""
        self._requireLocal()
        self.confirmedPassword(password, confirmation)
        answer = self._normalizeAnswer(answer)
        if not answer:
            raise AuthError(tr("Escribí la respuesta a tu pregunta."))
        with self._accounts(admin=False) as connection:
            row = connection.execute(
                "SELECT r.* FROM recuperacion_local r JOIN usuarios u ON u.id = r.usuario_id "
                "WHERE u.id = ? AND u.activo = 1",
                (userId,),
            ).fetchone()
            if not row or row["pregunta"] not in recoveryQuestions:
                raise AuthError(tr("Esta cuenta no tiene una pregunta disponible."))
            now = int(time.time())
            paused = tr("Se pausó la recuperación. Volvé a intentar en unos minutos.")
            if row["reintentar_en"] > now:
                raise AuthError(paused)
            if self._matches(answer, row["respuesta_hash"], row["salt"]):
                digest, salt = self._newHash(password)
                connection.execute(
                    "UPDATE usuarios SET password_hash = ?, salt = ? WHERE id = ? AND activo = 1",
                    (digest, salt, userId),
                )
                connection.execute(
                    "UPDATE recuperacion_local SET fallos = 0, reintentar_en = 0 WHERE usuario_id = ?",
                    (userId,),
                )
                return

            # La pausa afecta solo a la recuperación. El ingreso habitual sigue disponible.
            failures = row["fallos"] + 1
            blocked = failures >= _maxAttempts
            connection.execute(
                "UPDATE recuperacion_local SET fallos = ?, reintentar_en = ? WHERE usuario_id = ?",
                (0 if blocked else failures, now + _pauseSeconds if blocked else 0, userId),
            )

        # Avisamos después de confirmar la transacción para conservar los intentos fallidos.
        raise AuthError(paused if blocked else tr("La respuesta es incorrecta."))
