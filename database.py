"""
Database management for the Attendance Tracking System.
Uses SQLite for simple, file-based storage — no server needed.
"""

import sqlite3
import os
from datetime import date, datetime
import calendar

DB_PATH = os.path.join(os.path.dirname(__file__), "attendance.db")

MONTHLY_LEAVE_QUOTA = 4  # leaves per month per employee


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all tables if they do not exist."""
    conn = get_connection()
    c = conn.cursor()

    # Employees table
    c.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER UNIQUE NOT NULL,
            name        TEXT NOT NULL,
            username    TEXT,
            joined_on   TEXT NOT NULL DEFAULT (date('now'))
        )
    """)

    # Attendance records
    c.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            date        TEXT NOT NULL,
            status      TEXT NOT NULL CHECK(status IN ('present','leave','weekend','holiday')),
            marked_at   TEXT NOT NULL DEFAULT (datetime('now')),
            UNIQUE(employee_id, date),
            FOREIGN KEY(employee_id) REFERENCES employees(id)
        )
    """)

    conn.commit()
    conn.close()


# ─────────────────────────────── Employee ops ────────────────────────────────

def get_or_create_employee(telegram_id: int, name: str, username: str = None) -> dict:
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM employees WHERE telegram_id = ?", (telegram_id,))
    emp = c.fetchone()
    if emp is None:
        c.execute(
            "INSERT INTO employees (telegram_id, name, username) VALUES (?, ?, ?)",
            (telegram_id, name, username),
        )
        conn.commit()
        c.execute("SELECT * FROM employees WHERE telegram_id = ?", (telegram_id,))
        emp = c.fetchone()
    conn.close()
    return dict(emp)


def get_all_employees() -> list[dict]:
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM employees ORDER BY name")
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_employee_by_id(emp_id: int) -> dict | None:
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM employees WHERE id = ?", (emp_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None


# ─────────────────────────────── Attendance ops ──────────────────────────────

def mark_attendance(employee_id: int, status: str, for_date: str = None) -> bool:
    """Mark or update attendance. Returns True on success."""
    day = for_date or date.today().isoformat()
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("""
            INSERT INTO attendance (employee_id, date, status)
            VALUES (?, ?, ?)
            ON CONFLICT(employee_id, date) DO UPDATE SET status=excluded.status,
                                                         marked_at=datetime('now')
        """, (employee_id, day, status))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()


def get_attendance_for_day(day: str = None) -> list[dict]:
    """All attendance records for a given day."""
    day = day or date.today().isoformat()
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT e.name, e.username, a.status, a.marked_at
        FROM attendance a
        JOIN employees e ON e.id = a.employee_id
        WHERE a.date = ?
        ORDER BY e.name
    """, (day,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_employee_attendance_month(employee_id: int, year: int, month: int) -> list[dict]:
    conn = get_connection()
    c = conn.cursor()
    prefix = f"{year:04d}-{month:02d}"
    c.execute("""
        SELECT date, status, marked_at
        FROM attendance
        WHERE employee_id = ? AND date LIKE ?
        ORDER BY date
    """, (employee_id, f"{prefix}%"))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_leave_balance(employee_id: int, year: int = None, month: int = None) -> dict:
    """Return leave balance for the given month (defaults to current month)."""
    today = date.today()
    year = year or today.year
    month = month or today.month

    records = get_employee_attendance_month(employee_id, year, month)
    leaves_used = sum(1 for r in records if r["status"] == "leave")
    leaves_remaining = max(0, MONTHLY_LEAVE_QUOTA - leaves_used)

    return {
        "year": year,
        "month": month,
        "quota": MONTHLY_LEAVE_QUOTA,
        "used": leaves_used,
        "remaining": leaves_remaining,
    }


def get_today_status(employee_id: int) -> str | None:
    """Return today's attendance status for an employee, or None."""
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "SELECT status FROM attendance WHERE employee_id = ? AND date = ?",
        (employee_id, date.today().isoformat()),
    )
    row = c.fetchone()
    conn.close()
    return row["status"] if row else None


def get_monthly_summary(year: int = None, month: int = None) -> list[dict]:
    """Full monthly summary for all employees."""
    today = date.today()
    year = year or today.year
    month = month or today.month

    _, total_days = calendar.monthrange(year, month)
    # Count working days (Mon–Fri) up to today (or end of month)
    end_day = min(today.day if (year == today.year and month == today.month) else total_days, total_days)

    working_days = sum(
        1 for d in range(1, end_day + 1)
        if date(year, month, d).weekday() < 5
    )

    employees = get_all_employees()
    summary = []
    for emp in employees:
        records = get_employee_attendance_month(emp["id"], year, month)
        status_map = {r["date"]: r["status"] for r in records}
        present = sum(1 for s in status_map.values() if s == "present")
        leave = sum(1 for s in status_map.values() if s == "leave")
        leave_balance = get_leave_balance(emp["id"], year, month)

        summary.append({
            "id": emp["id"],
            "name": emp["name"],
            "username": emp["username"] or "—",
            "working_days": working_days,
            "present": present,
            "leave": leave,
            "unmarked": max(0, working_days - present - leave),
            "leave_remaining": leave_balance["remaining"],
            "leave_used": leave_balance["used"],
            "leave_quota": MONTHLY_LEAVE_QUOTA,
        })
    return summary


# Initialise on import
init_db()
