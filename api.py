import datetime as dt
import sqlite3
from decimal import Decimal
from typing import Annotated

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StringConstraints, field_validator

from database import create_table, get_connection

create_table()
app = FastAPI(title="Expense Tracker API")


class Expense(BaseModel):
    """The data a client must send to add or edit an expense."""

    date: dt.date
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    description: str = ""
    amount: str = Field(pattern=r"^[0-9]+(\.[0-9]{1,2})?$", examples=["120.50"])

    @field_validator("amount")
    @classmethod
    def check_range(cls, value):
        if not 0 < Decimal(value) <= 10_000_000:
            raise ValueError("Amount must be above 0 and at most 10000000")
        return value


def values_of(expense):
    """Turn an Expense into values for SQL."""
    return (
        expense.date.isoformat(),
        expense.category.title(),
        expense.description.strip(),
        expense.amount,
    )


@app.get("/expenses")
def list_expenses():
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM expenses ORDER BY date, id").fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.post("/expenses", status_code=201)
def add_expense(expense: Expense):
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO expenses (date, category, description, amount) "
        "VALUES (?, ?, ?, ?)",
        values_of(expense),
    )
    conn.commit()
    conn.close()
    return {"id": cursor.lastrowid}


@app.put("/expenses/{expense_id}")
def edit_expense(expense_id: int, expense: Expense):
    conn = get_connection()
    cursor = conn.execute(
        "UPDATE expenses SET date = ?, category = ?, description = ?, amount = ? "
        "WHERE id = ?",
        (*values_of(expense), expense_id),
    )
    conn.commit()
    conn.close()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Expense not found")
    return {"message": "Expense updated"}


@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id: int):
    conn = get_connection()
    cursor = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Expense not found")
    return {"message": "Expense deleted"}