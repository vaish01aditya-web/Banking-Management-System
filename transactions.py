from decimal import Decimal, InvalidOperation
from uuid import uuid4
from db_connection import get_cursor


def _amount(value):
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a valid amount, e.g. 250.00.")
    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    return amount


def _owned_account(cur, customer_id, account_number):
    cur.execute("""
        SELECT account_id, account_number, balance
        FROM accounts
        WHERE customer_id = %s AND account_number = %s AND is_active = TRUE
        FOR UPDATE
    """, (customer_id, account_number))
    account = cur.fetchone()
    if not account:
        raise ValueError("Active account not found or it does not belong to you.")
    return account


def deposit(customer_id, account_number, value):
    amount = _amount(value)
    with get_cursor(commit=True) as cur:
        account = _owned_account(cur, customer_id, account_number)
        cur.execute(
            "UPDATE accounts SET balance = balance + %s WHERE account_id = %s",
            (amount, account["account_id"])
        )
        cur.execute("""
            INSERT INTO transactions (account_id, transaction_type, amount, description)
            VALUES (%s, 'DEPOSIT', %s, 'Cash deposit')
        """, (account["account_id"], amount))


def withdraw(customer_id, account_number, value):
    amount = _amount(value)
    with get_cursor(commit=True) as cur:
        account = _owned_account(cur, customer_id, account_number)
        if account["balance"] < amount:
            raise ValueError("Insufficient funds.")
        cur.execute(
            "UPDATE accounts SET balance = balance - %s WHERE account_id = %s",
            (amount, account["account_id"])
        )
        cur.execute("""
            INSERT INTO transactions (account_id, transaction_type, amount, description)
            VALUES (%s, 'WITHDRAWAL', %s, 'Cash withdrawal')
        """, (account["account_id"], amount))


def transfer(customer_id, source_number, target_number, value):
    amount = _amount(value)
    if source_number == target_number:
        raise ValueError("Source and destination accounts must be different.")

    reference = uuid4()
    with get_cursor(commit=True) as cur:
        # Lock both rows in a consistent order to reduce deadlock risk.
        numbers = sorted([source_number, target_number])
        cur.execute("""
            SELECT account_id, account_number, customer_id, balance
            FROM accounts
            WHERE account_number = ANY(%s) AND is_active = TRUE
            ORDER BY account_number
            FOR UPDATE
        """, (numbers,))
        found = cur.fetchall()
        by_number = {row["account_number"]: row for row in found}

        source = by_number.get(source_number)
        target = by_number.get(target_number)
        if not source or source["customer_id"] != customer_id:
            raise ValueError("Your source account was not found.")
        if not target:
            raise ValueError("Destination account was not found.")
        if source["balance"] < amount:
            raise ValueError("Insufficient funds.")

        cur.execute(
            "UPDATE accounts SET balance = balance - %s WHERE account_id = %s",
            (amount, source["account_id"])
        )
        cur.execute(
            "UPDATE accounts SET balance = balance + %s WHERE account_id = %s",
            (amount, target["account_id"])
        )
        cur.execute("""
            INSERT INTO transactions
                (account_id, transaction_type, amount, description, reference_id)
            VALUES
                (%s, 'TRANSFER_OUT', %s, %s, %s),
                (%s, 'TRANSFER_IN', %s, %s, %s)
        """, (
            source["account_id"], amount, f"Transfer to {target_number}", str(reference),
            target["account_id"], amount, f"Transfer from {source_number}", str(reference)
        ))


def transaction_history(customer_id, account_number):
    with get_cursor() as cur:
        cur.execute("""
            SELECT t.transaction_type, t.amount, t.description, t.created_at,
                   t.reference_id
            FROM transactions t
            JOIN accounts a ON a.account_id = t.account_id
            WHERE a.customer_id = %s AND a.account_number = %s
            ORDER BY t.created_at DESC, t.transaction_id DESC
        """, (customer_id, account_number))
        return cur.fetchall()
