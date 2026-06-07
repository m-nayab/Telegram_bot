"""
Flask Admin Dashboard — Attendance Tracker
Provides a read-only (and action) web interface for administrators.
Run alongside bot.py (they share the same SQLite database).
"""

from flask import Flask, jsonify, render_template, request, abort
from flask_cors import CORS
from datetime import date
import os
from pathlib import Path
from dotenv import load_dotenv
import database as db

load_dotenv(dotenv_path=Path(__file__).parent / ".env", override=True)

app = Flask(__name__)
CORS(app)

ADMIN_SECRET = os.getenv("ADMIN_SECRET", "admin123")  # simple token auth


def check_auth():
    token = request.headers.get("X-Admin-Token") or request.args.get("token")
    return token == ADMIN_SECRET


# ─────────────────────────── API endpoints ───────────────────────────────────

@app.route("/api/summary")
def api_summary():
    if not check_auth():
        return jsonify({"error": "Unauthorized"}), 401
    today = date.today()
    year = int(request.args.get("year", today.year))
    month = int(request.args.get("month", today.month))
    return jsonify(db.get_monthly_summary(year, month))


@app.route("/api/today")
def api_today():
    if not check_auth():
        return jsonify({"error": "Unauthorized"}), 401
    day = request.args.get("date", date.today().isoformat())
    return jsonify(db.get_attendance_for_day(day))


@app.route("/api/employees")
def api_employees():
    if not check_auth():
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify(db.get_all_employees())


@app.route("/api/employee/<int:emp_id>/balance")
def api_balance(emp_id):
    if not check_auth():
        return jsonify({"error": "Unauthorized"}), 401
    today = date.today()
    year = int(request.args.get("year", today.year))
    month = int(request.args.get("month", today.month))
    return jsonify(db.get_leave_balance(emp_id, year, month))


@app.route("/api/employee/<int:emp_id>/attendance")
def api_emp_attendance(emp_id):
    if not check_auth():
        return jsonify({"error": "Unauthorized"}), 401
    today = date.today()
    year = int(request.args.get("year", today.year))
    month = int(request.args.get("month", today.month))
    return jsonify(db.get_employee_attendance_month(emp_id, year, month))


# Manual override endpoint (admin can correct records)
@app.route("/api/mark", methods=["POST"])
def api_mark():
    if not check_auth():
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json()
    employee_id = data.get("employee_id")
    status = data.get("status")
    for_date = data.get("date", date.today().isoformat())

    if not employee_id or status not in ("present", "leave", "weekend", "holiday"):
        return jsonify({"error": "Invalid payload"}), 400

    success = db.mark_attendance(employee_id, status, for_date)
    return jsonify({"success": success})


# ─────────────────────────── Web UI ──────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    port = int(os.getenv("DASHBOARD_PORT", 5000))
    print(f"[OK]  Admin dashboard running at http://localhost:{port}")
    print(f"[KEY] Admin token: {ADMIN_SECRET}")
    app.run(host="0.0.0.0", port=port, debug=False)
