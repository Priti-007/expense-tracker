import re
from datetime import date
from decimal import Decimal

from database import create_table, get_connection


def ask_date():
    """Ask for a date. Pressing Enter means today."""
    while True:
        text = input("Date (YYYY-MM-DD, Enter for today): ").strip()
        if not text:
            return date.today().isoformat()
        try:
            return date.fromisoformat(text).isoformat()
        except ValueError:
            print("Invalid date. Example: 2026-12-27")


def ask_category():
    """Ask until the category is not empty."""
    while True:
        text = input("Category: ").strip()
        if text:
            return text.title()
        print("Category cannot be empty.")


def ask_amount():
    """Ask for an amount in rupees and return it exactly as typed."""
    while True:
        text = input("Amount in rupees: ").strip()

        # Digits, then optionally a dot and 1 or 2 digits
        if not re.fullmatch(r"[0-9]+(\.[0-9]{1,2})?", text):
            print("Enter a number like 120 or 120.50")
            continue

        if not 0 < Decimal(text) <= 10_000_000:
            print("Amount must be above 0 and at most 10000000.")
            continue

        return text

def add_expense():
    """Collect the details and save one expense."""
    expense_date = ask_date()
    category = ask_category()
    description = input("Description (optional): ").strip()
    amount = ask_amount()

    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO expenses (date, category, description, amount) "
        "VALUES (?, ?, ?, ?)",
        (expense_date, category, description, amount),
    )
    conn.commit()
    conn.close()
    print(f"Saved expense #{cursor.lastrowid}")

def list_expenses():
    """Show all expenses, oldest date first."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, date, category, description, amount "
        "FROM expenses ORDER BY date, id"
    ).fetchall()
    conn.close()

    if not rows:
        print("No expenses yet.")
        return

    print(f"{'ID':<4}{'Date':<12}{'Category':<15}{'Amount':>12}  Description")
    for expense_id, expense_date, category, description, amount in rows:
        print(f"{expense_id:<4}{expense_date:<12}{category:<15}{amount:>12}  {description}")


def main():
    """Show the menu until the user chooses to exit."""
    create_table()
    while True:
        print("\n1. Add expense\n2. List expenses\n0. Exit")
        choice = input("Choose: ").strip()

        if choice == "1":
            add_expense()
        elif choice == "2":
            list_expenses()
        elif choice == "0":
            break
        else:
            print("Please choose 1, 2 or 0.")


if __name__ == "__main__":
    main()