import sqlite3
import os


DB_PATH = "database/tracks.db"


def get_connection():
    """
    Devuelve una conexión a la base de datos SQLite.
    """

    os.makedirs("database", exist_ok=True)

    return sqlite3.connect(DB_PATH)