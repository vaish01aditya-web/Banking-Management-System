import os
from contextlib import contextmanager
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "database": os.getenv("DB_NAME", "bank_management"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
    "port": os.getenv("DB_PORT", "5432"),
}


def get_connection():
    """Create a fresh connection. Callers must close it or use get_cursor()."""
    return psycopg2.connect(**DB_CONFIG)


@contextmanager
def get_cursor(commit=False):
    """
    Open a connection and dictionary cursor.
    Commits on success when commit=True; rolls back automatically on error.
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            yield cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize_database():
    """Create project tables if they do not already exist."""
    with get_cursor(commit=True) as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                customer_id BIGSERIAL PRIMARY KEY,
                full_name VARCHAR(120) NOT NULL,
                email VARCHAR(255) NOT NULL UNIQUE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS users (
                user_id BIGSERIAL PRIMARY KEY,
                customer_id BIGINT NOT NULL UNIQUE REFERENCES customers(customer_id) ON DELETE CASCADE,
                username VARCHAR(50) NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS accounts (
                account_id BIGSERIAL PRIMARY KEY,
                account_number VARCHAR(20) NOT NULL UNIQUE,
                customer_id BIGINT NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
                account_type VARCHAR(10) NOT NULL CHECK (account_type IN ('SAVINGS', 'CURRENT')),
                balance NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (balance >= 0),
                is_active BOOLEAN NOT NULL DEFAULT TRUE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS transactions (
                transaction_id BIGSERIAL PRIMARY KEY,
                account_id BIGINT NOT NULL REFERENCES accounts(account_id),
                transaction_type VARCHAR(20) NOT NULL
                    CHECK (transaction_type IN ('DEPOSIT', 'WITHDRAWAL', 'TRANSFER_IN', 'TRANSFER_OUT')),
                amount NUMERIC(14,2) NOT NULL CHECK (amount > 0),
                description TEXT,
                reference_id UUID,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_accounts_customer ON accounts(customer_id);
            CREATE INDEX IF NOT EXISTS idx_transactions_account_date
                ON transactions(account_id, created_at DESC);
        """)


def close_connection():
    """Connections are created per operation, so there is nothing persistent to close."""
    pass
