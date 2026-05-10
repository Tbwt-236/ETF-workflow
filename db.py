import psycopg2
from psycopg2 import pool
from config import settings

_pool: pool.SimpleConnectionPool | None = None


def init_pool(minconn: int = 1, maxconn: int = 10):
    global _pool
    _pool = pool.SimpleConnectionPool(
        minconn,
        maxconn,
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        dbname=settings.DB_NAME,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
    )


def get_conn():
    if _pool is None:
        init_pool()
    return _pool.getconn()


def put_conn(conn):
    if _pool is not None:
        _pool.putconn(conn)


def close_pool():
    if _pool is not None:
        _pool.closeall()
