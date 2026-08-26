import sqlite3
from core.paths import get_database_path


def get_connection():
    """
    Devuelve una conexión a la base de datos SQLite.
    """
    db_path = get_database_path()
    return sqlite3.connect(db_path)