# Carga y guardado de la configuración desde config.ini.

from __future__ import annotations

import configparser
from dataclasses import dataclass, field
from pathlib import Path

from .files import atomicWriter
from .i18n import tr


# Preferencias de la aplicación.
@dataclass(slots=True)
class Config:
    # Preferencias de la aplicación.
    #
    #     Los valores por defecto permiten arrancar sin config.ini: SQLite local,
    #     tema oscuro y respaldo al salir.
    #

    backend: str = "sqlite"
    sqlitePath: str = "data.db"
    pgHost: str = "localhost"
    pgPort: int = 5432
    pgDatabase: str = "inventario"
    pgUser: str = "inventario"
    pgPassword: str = field(default="", repr=False)
    pgSslMode: str | None = None
    allowRegistration: bool = False
    backupDir: str = "backups"
    backupKeep: int = 10
    pageSize: int = 50
    theme: str = "dark"
    language: str = "es"
    confirmExit: bool = True
    backupOnExit: bool = True

    @classmethod
    def load(cls, path: str | Path = "config.ini") -> Config:
        # Lee config.ini si existe; si no, devuelve los valores por defecto.
        cfg = cls()
        path = Path(path)
        if not path.exists():
            return cfg

        parser = configparser.ConfigParser(interpolation=None)
        with path.open(encoding="utf-8") as file:
            parser.read_file(file)

        if parser.has_section("database"):
            section = parser["database"]
            cfg.backend = section.get("backend", cfg.backend).strip().lower()
            cfg.sqlitePath = section.get("sqlite_path", cfg.sqlitePath)
            cfg.pgHost = section.get("pg_host", cfg.pgHost)
            cfg.pgPort = section.getint("pg_port", cfg.pgPort)
            cfg.pgDatabase = section.get("pg_dbname", cfg.pgDatabase)
            cfg.pgUser = section.get("pg_user", cfg.pgUser)
            cfg.pgPassword = section.get("pg_password", cfg.pgPassword)
            cfg.pgSslMode = section.get("pg_sslmode") or None

        if parser.has_section("security"):
            cfg.allowRegistration = parser.getboolean(
                "security", "allow_registration", fallback=False
            )

        if parser.has_section("respaldo"):
            section = parser["respaldo"]
            cfg.backupDir = section.get("backup_dir", cfg.backupDir)
            cfg.backupKeep = section.getint("backup_keep", cfg.backupKeep)

        if parser.has_section("ui"):
            ui = parser["ui"]
            cfg.pageSize = ui.getint(
                "page_size", ui.getint("pagina_tamano", cfg.pageSize)
            )
            # "tema" era la clave vieja; se acepta para no romper configs previas.
            cfg.theme = ui.get("theme", ui.get("tema", cfg.theme)).strip().lower()
            cfg.language = ui.get("language", cfg.language).strip().lower()
            cfg.confirmExit = ui.getboolean(
                "confirm_exit", ui.getboolean("confirmar_salida", cfg.confirmExit)
            )
            cfg.backupOnExit = ui.getboolean(
                "backup_on_exit", ui.getboolean("respaldo_al_salir", cfg.backupOnExit)
            )

        if cfg.backend not in ("sqlite", "postgres"):
            raise ValueError(
                tr("Backend desconocido en config.ini: {backend} (usa 'sqlite' o 'postgres')")
                .format(backend=repr(cfg.backend))
            )
        return cfg

    def save(self, path: str | Path = "config.ini") -> None:
        # Guarda las preferencias de la interfaz sin tocar el resto.
        path = Path(path)
        parser = configparser.ConfigParser(interpolation=None)
        if path.exists():
            with path.open(encoding="utf-8") as file:
                parser.read_file(file)
        if not parser.has_section("ui"):
            parser.add_section("ui")

        # Se limpian las claves viejas en español para no dejar valores
        # duplicados que confundan a quien lea el archivo.
        for legacy in ("pagina_tamano", "tema", "confirmar_salida", "respaldo_al_salir"):
            parser["ui"].pop(legacy, None)

        parser["ui"]["page_size"] = str(self.pageSize)
        parser["ui"]["theme"] = self.theme
        parser["ui"]["language"] = self.language
        parser["ui"]["confirm_exit"] = "true" if self.confirmExit else "false"
        parser["ui"]["backup_on_exit"] = "true" if self.backupOnExit else "false"
        with atomicWriter(path.resolve(), encoding="utf-8") as file:
            parser.write(file)
