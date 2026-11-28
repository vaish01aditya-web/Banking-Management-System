import bcrypt
from db_connection import get_cursor
from account import register_customer


def register_user(username, password, full_name, email):
    username = username.strip()
    if len(username) < 4:
        raise ValueError("Username must contain at least 4 characters.")
    if len(password) < 10:
        raise ValueError("For this demo, use a password of at least 10 characters.")
    if not full_name.strip():
        raise ValueError("Full name is required.")

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    # Both records are created atomically.
    with get_cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO customers (full_name, email) VALUES (%s, %s) RETURNING customer_id",
            (full_name.strip(), email.strip().lower())
        )
        customer_id = cur.fetchone()["customer_id"]
        cur.execute("""
            INSERT INTO users (customer_id, username, password_hash)
            VALUES (%s, %s, %s)
        """, (customer_id, username, password_hash))
    return customer_id


def login_user(username, password):
    with get_cursor() as cur:
        cur.execute("""
            SELECT u.customer_id, u.username, u.password_hash, c.full_name
            FROM users u
            JOIN customers c ON c.customer_id = u.customer_id
            WHERE u.username = %s
        """, (username.strip(),))
        user = cur.fetchone()

    if user and bcrypt.checkpw(password.encode("utf-8"), user["password_hash"].encode("utf-8")):
        return {
            "customer_id": user["customer_id"],
            "username": user["username"],
            "full_name": user["full_name"],
        }
    return None
