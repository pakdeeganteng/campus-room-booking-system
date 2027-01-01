import os

import psycopg
from psycopg.rows import dict_row

from app.config import get_port, required_env


def get_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=get_port("DB_PORT", 5434),
        dbname=os.getenv("DB_NAME", "campus_booking"),
        user=required_env("DB_USER"),
        password=required_env("DB_PASSWORD"),
        row_factory=dict_row,
    )
