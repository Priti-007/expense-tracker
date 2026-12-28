import hashlib
import hmac
import os
import re
import sqlite3
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import altair as alt
import pandas as pd
import streamlit as st

from database import get_connection

IST = timezone(timedelta(hours=5, minutes=30))
PURPLE = "#7C3AED"

# Dropdown choices: (unit, how many)
PERIODS = {
    "Last 7 days": ("days", 7),
    "Last 15 days": ("days", 15),
    "Last month": ("days", 30),
    "Last 3 months": ("months", 3),
    "Last 6 months": ("months", 6),
    "Last year": ("months", 12),
}


def set_background():
    """See-through purple patches over the light or dark theme background."""
    st.markdown(
        """
        <style>
        .stApp {
            background-image:
                radial-gradient(ellipse at 0% 45%, rgba(139,92,246,0.22) 0%, transparent 55%),
                radial-gradient(ellipse at 75% 0%, rgba(139,92,246,0.22) 0%, transparent 50%),
                radial-gradient(ellipse at 100% 75%, rgba(139,92,246,0.22) 0%, transparent 55%),
                linear-gradient(rgba(139,92,246,0.10), rgba(139,92,246,0.10));
            background-attachment: fixed;
        }
        [data-testid="stHeader"] { background: transparent; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def create_web_tables():
    """Separate tables for website users and their expenses."""
    conn = get_connection()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS web_users ("
        "username TEXT PRIMARY KEY, salt BLOB NOT NULL, password_hash BLOB NOT NULL)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS web_expenses ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, "
        "date TEXT NOT NULL, category TEXT NOT NULL, "
        "description TEXT, amount TEXT NOT NULL)"
    )
    conn.commit()
    conn.close()


def hash_password(password, salt):
    """Turn a password into a hash. The password itself is never stored."""
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def create_account(username, password):
    salt = os.urandom(16)
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO web_users VALUES (?, ?, ?)",
            (username, salt, hash_password(password, salt)),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def check_login(username, password):
    conn = get_connection()
    row = conn.execute(
        "SELECT salt, password_hash FROM web_users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()
    return row is not None and hmac.compare_digest(
        hash_password(password, row[0]), row[1]
    )


def login_page():
    log_in, sign_up = st.tabs(["Log in", "Create account"])

    with log_in:
        with st.form("login"):
            name = st.text_input("Username", key="login_name").strip().lower()
            password = st.text_input("Password", type="password", key="login_pass")
            if st.form_submit_button("Log in"):
                if check_login(name, password):
                    st.session_state.user = name
                    st.rerun()
                st.error("Wrong username or password.")

    with sign_up:
        with st.form("signup"):
            name = st.text_input("Username", key="new_name").strip().lower()
            password = st.text_input("Password", type="password", key="new_pass")
            if st.form_submit_button("Create account"):
                if len(name) < 3 or len(password) < 8:
                    st.error("Username needs 3+ characters, password 8+.")
                elif create_account(name, password):
                    st.success("Account created. Now open the Log in tab.")
                else:
                    st.error("That username is already taken.")


def add_expense_form(username, today):
    with st.expander("➕ Add expense"):
        with st.form("add", clear_on_submit=True):
            day = st.date_input("Date", value=today, max_value=today)
            category = st.text_input("Category").strip().title()
            description = st.text_input("Description (optional)").strip()
            amount = st.text_input("Amount in rupees").strip()
            if not st.form_submit_button("Save"):
                return

        if not category:
            st.error("Category cannot be empty.")
        elif not re.fullmatch(r"[0-9]+(\.[0-9]{1,2})?", amount) or not (
            0 < Decimal(amount) <= 10_000_000
        ):
            st.error("Enter an amount like 120 or 120.50, above 0.")
        else:
            conn = get_connection()
            conn.execute(
                "INSERT INTO web_expenses "
                "(username, date, category, description, amount) "
                "VALUES (?, ?, ?, ?, ?)",
                (username, day.isoformat(), category, description, amount),
            )
            conn.commit()
            conn.close()
            st.success("Expense saved.")


def load_expenses(username):
    """Read only this user's expenses."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT date, category, description, amount FROM web_expenses "
        "WHERE username = ? ORDER BY date, id",
        (username,),
    ).fetchall()
    conn.close()
    return rows


def category_totals(rows, start, end):
    totals = {}
    for day, category, _, amount in rows:
        if start <= date.fromisoformat(day) <= end:
            totals[category] = totals.get(category, Decimal(0)) + Decimal(amount)
    return totals


def month_start(today, back):
    """First day of the month that is `back` months before this one."""
    year, month = divmod(today.year * 12 + today.month - 1 - back, 12)
    return date(year, month + 1, 1)


def period_data(rows, today, period):
    """Labels and totals for the chosen period: daily or monthly bars."""
    unit, count = PERIODS[period]
    labels, amounts = [], []

    for back in range(count - 1, -1, -1):
        if unit == "days":
            start = end = today - timedelta(days=back)
            labels.append(start.strftime("%d %b"))
        else:
            start = month_start(today, back)
            end = month_start(today, back - 1) - timedelta(days=1)
            labels.append(start.strftime("%b %y"))
        amounts.append(sum(category_totals(rows, start, end).values(), Decimal(0)))

    return labels, amounts


def draw_chart(labels, amounts, label_name, kind):
    """Draw a purple line or bar chart with no zooming."""
    frame = pd.DataFrame({label_name: labels, "Amount": [float(a) for a in amounts]})
    base = alt.Chart(frame)
    if kind == "line":
        marked = base.mark_line(
            color=PURPLE, point=alt.OverlayMarkDef(color=PURPLE, size=90)
        )
    else:
        marked = base.mark_bar(color=PURPLE)
    chart = marked.encode(
        x=alt.X(
            f"{label_name}:N",
            sort=None,
            axis=alt.Axis(labelAngle=0, labelOverlap=True),
        ),
        y=alt.Y("Amount:Q", title="Amount (₹)"),
        tooltip=[label_name, "Amount"],
    ).properties(background="transparent")
    st.altair_chart(chart, width="stretch")


def expenses_table(rows, selected):
    """Table for the selected date, or the month and year the user picks."""
    left, month_box, year_box = st.columns([2, 1, 1], vertical_alignment="bottom")
    left.subheader("Expenses")

    this_year = datetime.now(IST).year
    month = month_box.selectbox(
        "Month", [f"{m:02d}" for m in range(1, 13)], index=None, placeholder="mm"
    )
    year = year_box.selectbox(
        "Year", list(range(this_year, 1999, -1)), index=None, placeholder="yyyy"
    )

    if month and year:
        shown = [row for row in rows if row[0][:7] == f"{year}-{month}"]
        empty_text = f"No expenses in {month}-{year}."
    else:
        shown = [row for row in rows if row[0] == selected.isoformat()]
        empty_text = "No expenses on this date."

    if not shown:
        st.info(empty_text)
        return

    total = sum((Decimal(row[3]) for row in shown), Decimal(0))
    table = shown + [("", "", "Total expenses", f"{total:.2f}")]
    st.dataframe(
        pd.DataFrame(table, columns=["Date", "Category", "Description", "Amount"]),
        hide_index=True,
    )


def weekly_message(rows, today):
    this_week = category_totals(rows, today - timedelta(days=6), today)
    last_week = category_totals(
        rows, today - timedelta(days=13), today - timedelta(days=7)
    )
    this_total = sum(this_week.values(), Decimal(0))
    difference = this_total - sum(last_week.values(), Decimal(0))

    if not this_week and not last_week:
        st.info("No expenses in the last 14 days.")
        return

    text = f"You spent ₹{this_total:,.2f} in the last 7 days"
    if not last_week:
        st.info(text + ". There is nothing from the week before to compare.")
    elif difference > 0:
        st.warning(text + f", ₹{difference:,.2f} more than the week before.")
    elif difference < 0:
        st.success(text + f", ₹{-difference:,.2f} less than the week before.")
    else:
        st.info(text + ", the same as the week before.")

    if this_week:
        top = max(this_week, key=this_week.get)
        st.write(f"**Highest spending:** {top} (₹{this_week[top]:,.2f})")


def dashboard(username):
    today = datetime.now(IST).date()
    st.write(f"Logged in as **{username}**")
    if st.button("Log out"):
        st.session_state.clear()
        st.rerun()

    add_expense_form(username, today)
    rows = load_expenses(username)

    st.subheader("Weekly message")
    weekly_message(rows, today)

    selected = st.date_input(
        "Select a date", value=today, max_value=today, format="YYYY-MM-DD"
    )
    day_rows = [row for row in rows if row[0] == selected.isoformat()]

    total = sum((Decimal(row[3]) for row in day_rows), Decimal(0))
    left, right = st.columns(2)
    left.metric("Total spent", f"₹{total:,.2f}")
    right.metric("Number of expenses", len(day_rows))

    if day_rows:
        st.subheader("Spending by category")
        totals = category_totals(rows, selected, selected)
        draw_chart(list(totals), list(totals.values()), "Category", "line")
    else:
        st.info("No expenses on this date.")

    period = st.selectbox("Period", list(PERIODS))
    st.subheader(period)
    labels, amounts = period_data(rows, today, period)
    label_name = "Day" if PERIODS[period][0] == "days" else "Month"
    draw_chart(labels, amounts, label_name, "bar")

    if rows:
        expenses_table(rows, selected)


st.set_page_config(page_title="Expense Dashboard", page_icon="💰")
set_background()
st.title("Expense Dashboard")
create_web_tables()

if "user" in st.session_state:
    dashboard(st.session_state.user)
else:
    login_page()