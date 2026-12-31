import hashlib
import hmac
import os
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import altair as alt
import pandas as pd
import psycopg
import streamlit as st

IST = timezone(timedelta(hours=5, minutes=30))
PURPLE = "#7C3AED"
MAX_ATTEMPTS = 5
LOCK_MINUTES = 15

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


# ---------- Database ----------

def connect():
    """Open a connection to Neon. It saves and closes after a 'with' block."""
    return psycopg.connect(st.secrets["DATABASE_URL"], connect_timeout=15)


def run(query, params=()):
    """Run one SQL command and return any rows."""
    with connect() as conn:
        cursor = conn.execute(query, params)
        return cursor.fetchall() if cursor.description else []


@st.cache_resource
def create_tables():
    run(
        "CREATE TABLE IF NOT EXISTS web_users ("
        "username TEXT PRIMARY KEY, salt BYTEA NOT NULL, "
        "password_hash BYTEA NOT NULL, "
        "failed_attempts INTEGER NOT NULL DEFAULT 0, "
        "locked_until TIMESTAMPTZ)"
    )
    run(
        "CREATE TABLE IF NOT EXISTS web_expenses ("
        "id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY, "
        "username TEXT NOT NULL REFERENCES web_users(username), "
        "date TEXT NOT NULL, category TEXT NOT NULL, "
        "description TEXT, amount TEXT NOT NULL)"
    )


# ---------- Accounts ----------

def hash_password(password, salt):
    """Turn a password into a hash. The password itself is never stored."""
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def create_account(username, password):
    salt = os.urandom(16)
    try:
        run(
            "INSERT INTO web_users (username, salt, password_hash) "
            "VALUES (%s, %s, %s)",
            (username, salt, hash_password(password, salt)),
        )
        return True
    except psycopg.errors.UniqueViolation:
        return False


def check_login(username, password):
    """Return 'ok', 'wrong' or 'locked'."""
    with connect() as conn:
        # FOR UPDATE makes simultaneous guesses wait for each other
        row = conn.execute(
            "SELECT salt, password_hash, failed_attempts, locked_until "
            "FROM web_users WHERE username = %s FOR UPDATE",
            (username,),
        ).fetchone()
        if row is None:
            return "wrong"

        salt, saved_hash, failed, locked_until = row
        now = datetime.now(timezone.utc)
        if locked_until and locked_until > now:
            return "locked"

        if hmac.compare_digest(hash_password(password, salt), saved_hash):
            result, failed, locked_until = "ok", 0, None
        else:
            result, failed, locked_until = "wrong", failed + 1, None
            if failed >= MAX_ATTEMPTS:
                result, failed = "locked", 0
                locked_until = now + timedelta(minutes=LOCK_MINUTES)

        conn.execute(
            "UPDATE web_users SET failed_attempts = %s, locked_until = %s "
            "WHERE username = %s",
            (failed, locked_until, username),
        )
        return result


def login_page():
    log_in, sign_up = st.tabs(["Log in", "Create account"])

    with log_in:
        with st.form("login"):
            name = st.text_input("Username", key="login_name").strip().lower()
            password = st.text_input("Password", type="password", key="login_pass")
            if st.form_submit_button("Log in"):
                result = check_login(name, password)
                if result == "ok":
                    st.session_state.user = name
                    st.rerun()
                elif result == "locked":
                    st.error(
                        f"Too many wrong attempts. Wait {LOCK_MINUTES} minutes."
                    )
                else:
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


# ---------- Expenses ----------

def input_error(category, amount):
    """Return an error message, or None if the input is fine."""
    if not category:
        return "Category cannot be empty."
    if not re.fullmatch(r"[0-9]+(\.[0-9]{1,2})?", amount) or not (
        0 < Decimal(amount) <= 10_000_000
    ):
        return "Enter an amount like 120 or 120.50, above 0."
    return None


def add_expense_form(username, today):
    with st.expander("➕ Add expense"):
        with st.form("add", clear_on_submit=True):
            day = st.date_input("Date", value=today, max_value=today)
            category = st.text_input("Category").strip().title()
            description = st.text_input("Description (optional)").strip()
            amount = st.text_input("Amount in rupees").strip()
            if not st.form_submit_button("Save"):
                return

        error = input_error(category, amount)
        if error:
            st.error(error)
        else:
            run(
                "INSERT INTO web_expenses "
                "(username, date, category, description, amount) "
                "VALUES (%s, %s, %s, %s, %s)",
                (username, day.isoformat(), category, description, amount),
            )
            st.success("Expense saved.")


def load_records(username):
    """Read only this user's expenses, including their IDs."""
    return run(
        "SELECT id, date, category, description, amount FROM web_expenses "
        "WHERE username = %s ORDER BY date, id",
        (username,),
    )


def finish(message):
    """Show a message after reloading the page with fresh data."""
    st.session_state.notice = message
    st.session_state.pop("edit_pick", None)
    st.rerun()


def edit_delete_form(username, records, today):
    with st.expander("✏️ Edit or delete expense"):
        if not records:
            st.write("No expenses yet.")
            return

        by_id = {row[0]: row for row in records}
        picked = st.selectbox(
            "Choose an expense",
            list(reversed(by_id)),
            index=None,
            format_func=lambda i: f"{by_id[i][1]} | {by_id[i][2]} | "
            f"₹{by_id[i][4]} | {by_id[i][3]}",
            key="edit_pick",
        )
        if picked is None:
            return

        _, old_date, old_category, old_description, old_amount = by_id[picked]
        with st.form(f"edit_{picked}"):
            day = st.date_input(
                "Date",
                value=date.fromisoformat(old_date),
                max_value=today,
                key=f"date_{picked}",
            )
            category = st.text_input(
                "Category", value=old_category, key=f"cat_{picked}"
            ).strip().title()
            description = st.text_input(
                "Description", value=old_description, key=f"desc_{picked}"
            ).strip()
            amount = st.text_input(
                "Amount in rupees", value=old_amount, key=f"amt_{picked}"
            ).strip()
            save = st.form_submit_button("Save changes")
            sure = st.checkbox("Yes, delete this expense", key=f"sure_{picked}")
            delete = st.form_submit_button("Delete")

        # "AND username" stops anyone changing another user's expense
        if save:
            error = input_error(category, amount)
            if error:
                st.error(error)
            else:
                run(
                    "UPDATE web_expenses SET date = %s, category = %s, "
                    "description = %s, amount = %s "
                    "WHERE id = %s AND username = %s",
                    (day.isoformat(), category, description, amount,
                     picked, username),
                )
                finish("Expense updated.")
        elif delete:
            if not sure:
                st.warning("Tick the box first, then press Delete.")
            else:
                run(
                    "DELETE FROM web_expenses WHERE id = %s AND username = %s",
                    (picked, username),
                )
                finish("Expense deleted.")


def category_totals(rows, start, end):
    totals = {}
    for day, category, _, amount in rows:
        if start <= date.fromisoformat(day) <= end:
            totals[category] = totals.get(category, Decimal(0)) + Decimal(amount)
    return totals


# ---------- Charts, table and message ----------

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

    if "notice" in st.session_state:
        st.success(st.session_state.pop("notice"))

    add_expense_form(username, today)
    records = load_records(username)
    edit_delete_form(username, records, today)
    rows = [record[1:] for record in records]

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
create_tables()

if "user" in st.session_state:
    dashboard(st.session_state.user)
else:
    login_page()