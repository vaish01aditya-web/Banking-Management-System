import csv
import io
from decimal import Decimal

import psycopg2
import streamlit as st

from account import create_account, list_customer_accounts
from authentication import login_user, register_user
from db_connection import initialize_database
from transactions import deposit, transaction_history, transfer, withdraw

st.set_page_config(
    page_title="Banking Management System",
    page_icon="🏦",
    layout="wide",
)


@st.cache_resource
def init_db_once():
    """Initialize PostgreSQL tables once per Streamlit server lifecycle."""
    initialize_database()
    return True


def format_inr(amount) -> str:
    return f"₹{Decimal(str(amount)):,.2f}"


def get_active_accounts(customer_id):
    accounts = list_customer_accounts(customer_id)
    return [acc for acc in accounts if acc["is_active"]]


def format_account_label(acc) -> str:
    return f"{acc['account_number']} ({acc['account_type']}) — {format_inr(acc['balance'])}"


def render_auth_page():
    st.title("🏦 Banking Management System")
    st.caption("Python • PostgreSQL • Streamlit")

    col_left, col_center, col_right = st.columns([1, 2, 1])
    with col_center:
        login_tab, register_tab = st.tabs(["Login", "Register"])

        with login_tab:
            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign In", use_container_width=True, type="primary")

            if submitted:
                if not username.strip() or not password:
                    st.warning("Please enter both username and password.")
                else:
                    try:
                        user = login_user(username, password)
                        if user:
                            st.session_state["user"] = user
                            st.rerun()
                        else:
                            st.error("Invalid username or password.")
                    except psycopg2.Error as exc:
                        st.error(f"Database error: {exc}")

        with register_tab:
            with st.form("register_form", clear_on_submit=False):
                full_name = st.text_input("Full Name")
                email = st.text_input("Email Address")
                username = st.text_input("Username", help="Minimum 4 characters")
                password = st.text_input("Password", type="password", help="Minimum 10 characters")
                confirm_password = st.text_input("Confirm Password", type="password")
                submitted = st.form_submit_button("Create Account", use_container_width=True, type="primary")

            if submitted:
                if "@" not in email or "." not in email:
                    st.error("Please enter a valid email address.")
                elif password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    try:
                        register_user(username, password, full_name, email)
                        st.success("Registration successful! Switch to the Login tab to sign in.")
                    except ValueError as exc:
                        st.error(str(exc))
                    except psycopg2.IntegrityError:
                        st.error("That username or email is already registered.")
                    except psycopg2.Error as exc:
                        st.error(f"Database error: {exc}")


def render_dashboard(user):
    st.header("Account Dashboard")
    accounts = list_customer_accounts(user["customer_id"])

    total_balance = sum((acc["balance"] for acc in accounts), Decimal("0.00"))
    savings_balance = sum(
        (acc["balance"] for acc in accounts if acc["account_type"] == "SAVINGS"),
        Decimal("0.00"),
    )
    current_balance = sum(
        (acc["balance"] for acc in accounts if acc["account_type"] == "CURRENT"),
        Decimal("0.00"),
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Balance", format_inr(total_balance))
    m2.metric("Total Accounts", len(accounts))
    m3.metric("Savings Balance", format_inr(savings_balance))
    m4.metric("Current Balance", format_inr(current_balance))

    st.divider()

    if not accounts:
        st.info("You don't have any bank accounts yet. Go to **Open Account** in the sidebar to create one.")
        return

    table_data = [
        {
            "Account Number": acc["account_number"],
            "Type": acc["account_type"],
            "Balance": format_inr(acc["balance"]),
            "Status": "Active" if acc["is_active"] else "Inactive",
            "Opened On": acc["created_at"].strftime("%Y-%m-%d %H:%M"),
        }
        for acc in accounts
    ]
    st.subheader("Your Accounts")
    st.dataframe(table_data, use_container_width=True, hide_index=True)


def render_open_account(user):
    st.header("Open a New Bank Account")

    with st.form("open_account_form"):
        account_type = st.selectbox("Account Type", ["SAVINGS", "CURRENT"])
        opening_deposit = st.number_input(
            "Opening Deposit (₹)",
            min_value=0.00,
            value=0.00,
            step=100.00,
            format="%.2f",
        )
        submitted = st.form_submit_button("Create Bank Account", type="primary")

    if submitted:
        try:
            acc_number = create_account(
                user["customer_id"],
                account_type,
                f"{opening_deposit:.2f}",
            )
            st.success(f"{account_type} account created successfully! Account Number: **{acc_number}**")
        except (ValueError, psycopg2.Error) as exc:
            st.error(f"Could not create account: {exc}")


def render_deposit_withdraw(user):
    st.header("Deposit & Withdraw")
    accounts = get_active_accounts(user["customer_id"])

    if not accounts:
        st.info("You need at least one active account to make a deposit or withdrawal.")
        return

    account_map = {format_account_label(acc): acc["account_number"] for acc in accounts}
    dep_tab, with_tab = st.tabs(["Deposit", "Withdraw"])

    with dep_tab:
        with st.form("deposit_form"):
            selected_label = st.selectbox("Select Account", list(account_map.keys()), key="dep_acc")
            amount = st.number_input("Deposit Amount (₹)", min_value=0.01, value=500.00, step=100.00, format="%.2f")
            submitted = st.form_submit_button("Deposit Funds", type="primary")

        if submitted:
            try:
                deposit(user["customer_id"], account_map[selected_label], f"{amount:.2f}")
                st.success(f"Deposited {format_inr(amount)} successfully.")
                st.rerun()
            except (ValueError, psycopg2.Error) as exc:
                st.error(f"Deposit failed: {exc}")

    with with_tab:
        with st.form("withdraw_form"):
            selected_label = st.selectbox("Select Account", list(account_map.keys()), key="with_acc")
            amount = st.number_input("Withdrawal Amount (₹)", min_value=0.01, value=100.00, step=100.00, format="%.2f")
            submitted = st.form_submit_button("Withdraw Funds", type="primary")

        if submitted:
            try:
                withdraw(user["customer_id"], account_map[selected_label], f"{amount:.2f}")
                st.success(f"Withdrew {format_inr(amount)} successfully.")
                st.rerun()
            except (ValueError, psycopg2.Error) as exc:
                st.error(f"Withdrawal failed: {exc}")


def render_transfer(user):
    st.header("Transfer Funds")
    accounts = get_active_accounts(user["customer_id"])

    if not accounts:
        st.info("You need at least one active account to initiate a transfer.")
        return

    account_map = {format_account_label(acc): acc["account_number"] for acc in accounts}

    with st.form("transfer_form"):
        source_label = st.selectbox("From Account", list(account_map.keys()))
        target_number = st.text_input(
            "Destination Account Number",
            placeholder="Enter 10-digit recipient account number",
        )
        amount = st.number_input("Transfer Amount (₹)", min_value=0.01, value=100.00, step=100.00, format="%.2f")
        submitted = st.form_submit_button("Send Transfer", type="primary")

    if submitted:
        if not target_number.strip():
            st.warning("Please enter a destination account number.")
        else:
            try:
                transfer(
                    user["customer_id"],
                    account_map[source_label],
                    target_number.strip(),
                    f"{amount:.2f}",
                )
                st.success(f"Transferred {format_inr(amount)} to account **{target_number.strip()}**.")
                st.rerun()
            except (ValueError, psycopg2.Error) as exc:
                st.error(f"Transfer failed: {exc}")


def render_history(user):
    st.header("Transaction History")
    accounts = list_customer_accounts(user["customer_id"])

    if not accounts:
        st.info("No accounts found.")
        return

    account_map = {format_account_label(acc): acc["account_number"] for acc in accounts}
    col1, col2 = st.columns([2, 1])

    with col1:
        selected_label = st.selectbox("Select Account", list(account_map.keys()))
    with col2:
        tx_filter = st.multiselect(
            "Filter by Type",
            options=["DEPOSIT", "WITHDRAWAL", "TRANSFER_IN", "TRANSFER_OUT"],
            default=["DEPOSIT", "WITHDRAWAL", "TRANSFER_IN", "TRANSFER_OUT"],
        )

    selected_account = account_map[selected_label]
    rows = transaction_history(user["customer_id"], selected_account)
    filtered_rows = [r for r in rows if r["transaction_type"] in tx_filter]

    if not filtered_rows:
        st.info("No matching transactions found for this account.")
        return

    formatted_rows = [
        {
            "Date & Time": r["created_at"].strftime("%Y-%m-%d %H:%M:%S"),
            "Type": r["transaction_type"],
            "Amount": format_inr(r["amount"]),
            "Description": r["description"] or "",
            "Reference ID": str(r["reference_id"]) if r["reference_id"] else "—",
        }
        for r in filtered_rows
    ]

    st.dataframe(formatted_rows, use_container_width=True, hide_index=True)

    # Export statement to CSV
    csv_buffer = io.StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=list(formatted_rows[0].keys()))
    writer.writeheader()
    writer.writerows(formatted_rows)

    st.download_button(
        label="Download Statement (CSV)",
        data=csv_buffer.getvalue(),
        file_name=f"statement_{selected_account}.csv",
        mime="text/csv",
    )


def main():
    try:
        init_db_once()
    except Exception as exc:
        st.error(f"Could not connect to PostgreSQL: {exc}")
        st.info("Make sure PostgreSQL is running and your `.env` credentials are configured.")
        return

    user = st.session_state.get("user")
    if not user:
        render_auth_page()
        return

    with st.sidebar:
        st.title("🏦 Bank Portal")
        st.markdown(f"**{user['full_name']}**  \n`@{user['username']}`")
        st.divider()

        page = st.radio(
            "Navigation",
            [
                "Dashboard",
                "Open Account",
                "Deposit / Withdraw",
                "Transfer",
                "Transaction History",
            ],
            label_visibility="collapsed",
        )

        st.divider()
        if st.button("Logout", use_container_width=True):
            st.session_state.pop("user", None)
            st.rerun()

    if page == "Dashboard":
        render_dashboard(user)
    elif page == "Open Account":
        render_open_account(user)
    elif page == "Deposit / Withdraw":
        render_deposit_withdraw(user)
    elif page == "Transfer":
        render_transfer(user)
    elif page == "Transaction History":
        render_history(user)


if __name__ == "__main__":
    main()