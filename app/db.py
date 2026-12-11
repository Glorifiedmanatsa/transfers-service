import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()


def get_conn():
    """Open a new database connection using settings from environment variables."""
    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "transfers"),
        user=os.getenv("POSTGRES_USER", "transfers"),
        password=os.getenv("POSTGRES_PASSWORD", ""),
        row_factory=dict_row,
        connect_timeout=5,
    )
