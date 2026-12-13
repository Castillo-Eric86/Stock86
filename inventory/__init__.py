# Aplicación de escritorio para inventario (PySide6 + SQLite/PostgreSQL).

from datetime import datetime

# Autor: Castillo-Eric86
__version__ = "0.1.0"


def nowStr() -> str:
    # Devuelve la fecha y hora actual como texto ordenable.
    #
    #     Se guarda así en la base para que funcione igual en SQLite y en
    #     PostgreSQL, sin depender de los tipos de fecha propios de cada motor.
    #
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
