from account import register_customer, create_account, list_customer_accounts
from authentication import register_user, login_user
from transactions import deposit, withdraw, transfer, transaction_history
from db_connection import initialize_database, close_connection


def logged_in_menu(user):
    while True:
        print(f"\n--- BANKING MENU | {user['username']} ---")
        print("1. Create bank account")
        print("2. View my accounts")
        print("3. Deposit")
        print("4. Withdraw")
        print("5. Transfer")
        print("6. Transaction history")
        print("7. Logout")
        choice = input("Choose: ").strip()

        try:
            if choice == "1":
                account_type = input("Account type (SAVINGS/CURRENT): ").strip().upper()
                opening = input("Opening deposit (default 0): ").strip() or "0"
                account_no = create_account(user["customer_id"], account_type, opening)
                print(f"Account created. Account number: {account_no}")
            elif choice == "2":
                accounts = list_customer_accounts(user["customer_id"])
                if not accounts:
                    print("No accounts found.")
                for a in accounts:
                    print(f"Account: {a['account_number']} | Type: {a['account_type']} | Balance: ₹{a['balance']}")
            elif choice == "3":
                acc = input("Your account number: ").strip()
                amount = input("Deposit amount: ").strip()
                deposit(user["customer_id"], acc, amount)
                print("Deposit successful.")
            elif choice == "4":
                acc = input("Your account number: ").strip()
                amount = input("Withdrawal amount: ").strip()
                withdraw(user["customer_id"], acc, amount)
                print("Withdrawal successful.")
            elif choice == "5":
                source = input("From account number: ").strip()
                target = input("To account number: ").strip()
                amount = input("Transfer amount: ").strip()
                transfer(user["customer_id"], source, target, amount)
                print("Transfer successful.")
            elif choice == "6":
                acc = input("Account number: ").strip()
                rows = transaction_history(user["customer_id"], acc)
                if not rows:
                    print("No transactions found.")
                for row in rows:
                    print(f"{row['created_at']} | {row['transaction_type']} | ₹{row['amount']} | {row['description']}")
            elif choice == "7":
                print("Logged out.")
                return
            else:
                print("Invalid choice.")
        except (ValueError, RuntimeError) as exc:
            print(f"Could not complete operation: {exc}")


def main():
    try:
        initialize_database()
    except Exception as exc:
        print(f"Could not initialize database: {exc}")
        print("Check PostgreSQL is running and your .env settings are correct.")
        return

    print("================================")
    print("     BANKING MANAGEMENT SYSTEM")
    print("================================")
    while True:
        print("\n1. Register")
        print("2. Login")
        print("3. Exit")
        choice = input("Choose: ").strip()

        try:
            if choice == "1":
                username = input("Choose username: ").strip()
                password = input("Choose password: ")
                name = input("Full name: ").strip()
                email = input("Email: ").strip()
                register_user(username, password, name, email)
                print("Registration successful. You can now log in.")
            elif choice == "2":
                username = input("Username: ").strip()
                password = input("Password: ")
                user = login_user(username, password)
                if user:
                    print(f"Welcome, {user['full_name']}!")
                    logged_in_menu(user)
                else:
                    print("Invalid username or password.")
            elif choice == "3":
                print("Thank you for using the demo banking system.")
                break
            else:
                print("Invalid choice.")
        except (ValueError, RuntimeError) as exc:
            print(f"Error: {exc}")

    close_connection()


if __name__ == "__main__":
    main()
