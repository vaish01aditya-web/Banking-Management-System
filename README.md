# Banking Management System (Python + PostgreSQL)

A learning/demo project using Python, PostgreSQL, pgAdmin, psycopg2, bcrypt and a terminal interface.

## Features

- User registration and login (passwords hashed with bcrypt)
- Customer and bank-account creation
- Savings and current account types
- Account listing
- Deposits and withdrawals
- Transfers between accounts
- Transaction history
- Parameterized SQL queries
- PostgreSQL transactions and row locking for money operations

## 1. Requirements

- Python 3.10+
- PostgreSQL server installed and running
- pgAdmin 4 (for database administration)

pgAdmin is not the database server. The Python program connects to PostgreSQL directly.

## 2. Create the database

In pgAdmin, connect to your PostgreSQL server, right-click **Databases → Create → Database**, and name it:

`bank_management`

You do not need to create the tables manually. `main.py` creates them on first run. Alternatively, open the Query Tool for `bank_management` and run `schema.sql`.

## 3. Set up Python

Open a terminal in this project directory:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Windows Command Prompt:

```cmd
.venv\Scripts\activate.bat
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## 4. Configure your database password

Copy `.env.example` to a new file named `.env`.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Windows Command Prompt:

```cmd
copy .env.example .env
```

Edit `.env` and enter your PostgreSQL details. For a standard local installation:

```env
DB_HOST=localhost
DB_NAME=bank_management
DB_USER=postgres
DB_PASSWORD=your_actual_postgres_password
DB_PORT=5432
```

Do not share `.env` or upload it to GitHub. It contains your database credentials.

## 5. Run the project

```bash
python main.py
```

Choose **Register**, create a user, then log in.

To create an account, choose account type `SAVINGS` or `CURRENT`. You can then deposit, withdraw, transfer and view transaction history.

## Project structure

```text
Banking_Management_System/
├── main.py
├── db_connection.py
├── account.py
├── transactions.py
├── authentication.py
├── requirements.txt
├── .env.example
├── schema.sql
└── README.md
```

## Important design notes

- Amounts use Python `Decimal` and PostgreSQL `NUMERIC`, not floating-point numbers.
- SQL values are passed as parameters (`%s`), not concatenated into SQL strings.
- Deposits, withdrawals and transfers update balances and write ledger entries in a database transaction.
- Transfers lock account rows while checking and changing balances.
- The demo allows a logged-in user to transfer money to any existing active destination account number. It does not expose another customer's account list.
- The app is an educational prototype, not production banking software. It does not implement regulatory compliance, KYC, MFA, fraud monitoring, audit controls, encryption/key management, rate limiting, or operational safeguards needed by a real financial institution.
