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
    conn.execute(
        "INSERT INTO expenses (date, category, description, amount) "
        "VALUES (?, ?, ?, ?)",
        (expense_date, category, description, amount),
    )
    conn.commit()
    conn.close()
    print("Expense saved.")


def get_expenses():
    """Return all expenses, oldest date first."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, date, category, description, amount "
        "FROM expenses ORDER BY date, id"
    ).fetchall()
    conn.close()
    return rows


def list_expenses():
    """Show all expenses, numbered 1, 2, 3..."""
    rows = get_expenses()
    if not rows:
        print("No expenses yet.")
        return rows

    print(f"{'No.':<5}{'Date':<12}{'Category':<15}{'Amount':>12}  Description")
    for number, row in enumerate(rows, start=1):
        _, expense_date, category, description, amount = row
        print(f"{number:<5}{expense_date:<12}{category:<15}{amount:>12}  {description}")
    return rows


def ask_expense(action):
    """Show the list and return (number, database ID) of the chosen row."""
    rows = list_expenses()
    if not rows:
        return None

    text = input(f"No. to {action}: ").strip()
    if not re.fullmatch(r"[0-9]{1,9}", text) or not 1 <= int(text) <= len(rows):
        print("No expense with that number.")
        return None

    number = int(text)
    return number, rows[number - 1][0]


def edit_expense():
    """Change one field of an existing expense."""
    chosen = ask_expense("edit")
    if chosen is None:
        return
    number, expense_id = chosen

    print("\n1. Date\n2. Category\n3. Description\n4. Amount")
    choice = input("Change which field: ").strip()

    if choice == "1":
        column, value = "date", ask_date()
    elif choice == "2":
        column, value = "category", ask_category()
    elif choice == "3":
        column, value = "description", input("Description: ").strip()
    elif choice == "4":
        column, value = "amount", ask_amount()
    else:
        print("Nothing changed.")
        return

    # column comes only from the fixed names above, never from typed text
    conn = get_connection()
    conn.execute(
        f"UPDATE expenses SET {column} = ? WHERE id = ?", (value, expense_id)
    )
    conn.commit()
    conn.close()
    print(f"Updated expense {number}.")


def delete_expense():
    """Delete one expense after confirmation."""
    chosen = ask_expense("delete")
    if chosen is None:
        return
    number, expense_id = chosen

    if input(f"Delete expense {number}? (y/n): ").strip().lower() != "y":
        print("Nothing deleted.")
        return

    conn = get_connection()
    conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()
    print(f"Deleted expense {number}.")


def main():
    """Show the menu until the user chooses to exit."""
    create_table()
    actions = {
        "1": add_expense,
        "2": list_expenses,
        "3": edit_expense,
        "4": delete_expense,
    }
    while True:
        print("\n1. Add\n2. List\n3. Edit\n4. Delete\n0. Exit")
        choice = input("Choose: ").strip()

        if choice == "0":
            break
        if choice in actions:
            actions[choice]()
        else:
            print("Please choose 1, 2, 3, 4 or 0.")


if __name__ == "__main__":
    main()