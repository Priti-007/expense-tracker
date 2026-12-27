import sqlite3
from pathlib import Path

# The database file sits in the same folder as this script
DB_PATH = Path(__file__).parent / "expenses.db"


def get_connection():
    """Open a connection to the SQLite database."""
    return sqlite3.connect(DB_PATH)


def create_table():
    """Create the expenses table if it does not exist yet."""
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            amount_paise INTEGER NOT NULL CHECK (amount_paise > 0)
        )
    """)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_table()
    print(f"Database ready: {DB_PATH}")