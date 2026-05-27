import sqlite3
from pathlib import Path

# ======================================================
# DATABASE PATH
# ======================================================

Path("data").mkdir(exist_ok=True)

DB_PATH = "data/atm.db"


# ======================================================
# DATABASE CONNECTION
# ======================================================

def get_connection():

    conn = sqlite3.connect(
        DB_PATH,
        timeout=30,
        check_same_thread=False
    )

    conn.row_factory = sqlite3.Row

    return conn


# ======================================================
# INITIALIZE DATABASE
# ======================================================

def init_db():

    conn = get_connection()

    cursor = conn.cursor()

    # USERS TABLE

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            username TEXT UNIQUE NOT NULL,

            account_number TEXT UNIQUE NOT NULL,

            pin TEXT NOT NULL,

            balance REAL DEFAULT 0,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # TRANSACTIONS TABLE

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER,

            transaction_type TEXT,

            amount REAL,

            balance_after REAL,

            transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()

    conn.close()