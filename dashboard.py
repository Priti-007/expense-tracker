from decimal import Decimal

import pandas as pd
import streamlit as st

from database import create_table, get_connection

# Made-up data for the public demo
SAMPLE_ROWS = [
    ("2026-12-21", "Food", "Lunch", "120.50"),
    ("2026-12-22", "Travel", "Bus", "60"),
    ("2026-12-23", "Grocery", "Weekly items", "450"),
    ("2026-12-24", "Food", "Snacks", "90"),
    ("2026-12-25", "Shopping", "T-shirt", "799"),
    ("2026-12-26", "Travel", "Auto", "40.50"),
]
COLUMNS = ["Date", "Category", "Description", "Amount"]


def load_my_expenses():
    """Read expenses from the local database."""
    create_table()
    conn = get_connection()
    rows = conn.execute(
        "SELECT date, category, description, amount "
        "FROM expenses ORDER BY date, id"
    ).fetchall()
    conn.close()
    return rows


st.set_page_config(page_title="Expense Dashboard", page_icon="💰")
st.title("💰 Expense Dashboard")

my_rows = load_my_expenses()
use_sample = st.toggle("Show sample data", value=not my_rows)
rows = SAMPLE_ROWS if use_sample else my_rows

if not rows:
    st.info("No expenses yet. Add some with tracker.py.")
    st.stop()

data = pd.DataFrame(rows, columns=COLUMNS)

# Decimal keeps the total exact; numbers are needed for the charts
total = sum(Decimal(amount) for amount in data["Amount"])
chart_data = data.assign(Amount=data["Amount"].astype(float))

left, right = st.columns(2)
left.metric("Total spent", f"₹{total:,.2f}")
right.metric("Number of expenses", len(data))

st.subheader("Spending by category")
st.bar_chart(chart_data.groupby("Category")["Amount"].sum())

st.subheader("Spending by date")
st.bar_chart(chart_data.groupby("Date")["Amount"].sum())

st.subheader("All expenses")
st.dataframe(data, hide_index=True)