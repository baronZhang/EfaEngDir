# pyright: reportMissingImports=false, reportUnknownMemberType=false, reportUntypedFunctionDecorator=false
import pytest
import os


@pytest.fixture(scope="session")
def db_conn():
    from src.db.connection import get_connection, close_connection

    conn = get_connection()
    yield conn
    close_connection(conn)


@pytest.fixture
def synthetic_vocab_data():
    return [
        {"word": "hello", "cefr": "A1", "gse": 25, "topic": "Greetings"},
        {"word": "world", "cefr": "A1", "gse": 26, "topic": "Nature"},
    ]


@pytest.fixture
def db_dsn():
    return {
        "host": os.getenv("DB_HOST", ""),
        "port": os.getenv("DB_PORT", ""),
        "dbname": os.getenv("DB_NAME", ""),
        "user": os.getenv("DB_USER", ""),
    }
