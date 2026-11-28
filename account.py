import secrets
from decimal import Decimal, InvalidOperation
from db_connection import get_cursor


def _positive_amount(value, allow_zero=False):
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a valid amount, for example 500 or 500.50.")
    if amount < 0 or (amount == 0 and not allow_zero):
        raise ValueError("Amount must be greater than zero.")
    return amount


def register_customer(full_name, email):
    full_name, email = full_name.strip(), email.strip().lower()
    if not full_name or not email or "@" not in email:
        raise ValueError("Enter a valid full name and email address.")
    with get_cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO customers (full_name, email) VALUES (%s, %s) RETURNING customer_id",
            (full_name, email)
        )
        return cur.fetchone()["customer_id"]



def create_account(customer_id, account_type, opening_deposit="0"):
    account_type = account_type.strip().upper()

    if account_type not in ("SAVINGS", "CURRENT"):
        raise ValueError("Account type must be SAVINGS or CURRENT.")

    amount = _positive_amount(opening_deposit, allow_zero=True)

    account_number = str(
        secrets.randbelow(9_000_000_000) + 1_000_000_000
    )

    with get_cursor(commit=True) as cur:

        cur.execute(
            "SELECT 1 FROM customers WHERE customer_id = %s",
            (customer_id,)
        )

        if not cur.fetchone():
            raise ValueError("Customer does not exist.")

        cur.execute("""
            INSERT INTO accounts
                (account_number, customer_id, account_type, balance)
            VALUES (%s, %s, %s, %s)
            RETURNING account_number
        """, (account_number, customer_id, account_type, amount))

        # Fetch the result immediately!
        result = cur.fetchone()
        account_number = result["account_number"]

        if amount > 0:
            cur.execute("""
                INSERT INTO transactions
                    (account_id, transaction_type, amount, description)
                SELECT account_id, 'DEPOSIT', %s, 'Opening deposit'
                FROM accounts
                WHERE account_number = %s
            """, (amount, account_number))

        return account_number

def list_customer_accounts(customer_id):
    with get_cursor() as cur:
        cur.execute("""
            SELECT account_number, account_type, balance, is_active, created_at
            FROM accounts
            WHERE customer_id = %s
            ORDER BY created_at DESC
        """, (customer_id,))
        return cur.fetchall()
