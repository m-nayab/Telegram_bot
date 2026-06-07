"""
Telegram Bot — Attendance Tracker
----------------------------------
Commands available to employees:
  /start   – register and get welcome message
  /mark    – mark today's attendance (Present / On Leave)
  /status  – view today's status + leave balance
  /help    – show help

Admin commands (ADMIN_IDS list):
  /today   – see who has/has not marked today
  /summary – full monthly summary table
"""

import logging
import os
from pathlib import Path
from datetime import date, datetime
from dotenv import load_dotenv
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

import database as db

# Explicitly load the .env sitting next to this file (override=True ensures
# it wins over any stale .env found in a parent directory)
ENV_PATH = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
# Comma-separated list of Telegram user IDs who are admins
ADMIN_IDS_RAW = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = [int(x.strip()) for x in ADMIN_IDS_RAW.split(",") if x.strip().isdigit()]

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

CALENDAR_EMOJI = {
    "present": "✅",
    "leave": "🏖️",
    "weekend": "📅",
    "holiday": "🎉",
    None: "❓",
}

MONTHS = [
    "January","February","March","April","May","June",
    "July","August","September","October","November","December"
]


def is_admin(telegram_id: int) -> bool:
    return telegram_id in ADMIN_IDS


def is_weekend() -> bool:
    return date.today().weekday() >= 5  # Saturday=5, Sunday=6


# ─────────────────────────────── /start ──────────────────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    emp = db.get_or_create_employee(
        telegram_id=user.id,
        name=user.full_name,
        username=user.username,
    )
    today_status = db.get_today_status(emp["id"])
    balance = db.get_leave_balance(emp["id"])

    welcome = (
        f"👋 Hello, *{user.first_name}*!\n\n"
        f"Welcome to the *Attendance Tracker* bot.\n\n"
        f"📊 *This month's leave balance:*\n"
        f"  Used: {balance['used']} / {balance['quota']}\n"
        f"  Remaining: {balance['remaining']}\n\n"
        f"Today's status: {CALENDAR_EMOJI.get(today_status, '❓')} "
        f"{'*' + today_status.capitalize() + '*' if today_status else '_Not marked yet_'}\n\n"
        f"Use /mark to mark today's attendance or /help for all commands."
    )
    await update.message.reply_markdown(welcome)


# ─────────────────────────────── /help ───────────────────────────────────────

async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    lines = [
        "🤖 *Attendance Bot — Commands*\n",
        "/mark   — Mark today's attendance",
        "/status — Check your status & leave balance",
        "/start  — Re-register / see welcome",
    ]
    if is_admin(user.id):
        lines += [
            "\n👑 *Admin Commands:*",
            "/today   — See today's attendance snapshot",
            "/summary — Full monthly team summary",
        ]
    await update.message.reply_markdown("\n".join(lines))


# ─────────────────────────────── /mark ───────────────────────────────────────

async def cmd_mark(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    emp = db.get_or_create_employee(user.id, user.full_name, user.username)

    if is_weekend():
        await update.message.reply_text(
            "🌅 It's the weekend — no need to mark attendance. Enjoy your time off! 🎉"
        )
        return

    today_status = db.get_today_status(emp["id"])
    current_label = (
        f"Current: {CALENDAR_EMOJI.get(today_status)} *{today_status.capitalize()}*\n\n"
        if today_status
        else ""
    )

    keyboard = [
        [
            InlineKeyboardButton("✅  Present", callback_data="mark:present"),
            InlineKeyboardButton("🏖️  On Leave", callback_data="mark:leave"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_markdown(
        f"{current_label}Mark your attendance for *{date.today().strftime('%A, %d %B %Y')}*:",
        reply_markup=reply_markup,
    )


async def handle_mark_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    _, status = query.data.split(":")
    user = query.from_user
    emp = db.get_or_create_employee(user.id, user.full_name, user.username)

    success = db.mark_attendance(emp["id"], status)
    balance = db.get_leave_balance(emp["id"])

    if success:
        emoji = CALENDAR_EMOJI[status]
        msg = (
            f"{emoji} *{status.capitalize()}* marked for "
            f"*{date.today().strftime('%d %B %Y')}*!\n\n"
            f"📊 Leave balance this month: "
            f"{balance['remaining']} remaining / {balance['quota']} total"
        )
    else:
        msg = "❌ Something went wrong. Please try /mark again."

    await query.edit_message_text(msg, parse_mode="Markdown")


# ─────────────────────────────── /status ─────────────────────────────────────

async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    emp = db.get_or_create_employee(user.id, user.full_name, user.username)

    today_status = db.get_today_status(emp["id"])
    balance = db.get_leave_balance(emp["id"])
    today = date.today()

    # Build a simple visual for the current month
    records = db.get_employee_attendance_month(emp["id"], today.year, today.month)
    status_map = {r["date"]: r["status"] for r in records}

    bar = ""
    import calendar
    _, days_in_month = calendar.monthrange(today.year, today.month)
    for d in range(1, days_in_month + 1):
        day_date = date(today.year, today.month, d)
        if day_date > today:
            break
        key = day_date.isoformat()
        if day_date.weekday() >= 5:
            bar += "🟦"  # weekend
        elif key in status_map:
            bar += "🟩" if status_map[key] == "present" else "🟨"
        else:
            bar += "⬜"

    msg = (
        f"📋 *Your Attendance — {MONTHS[today.month - 1]} {today.year}*\n\n"
        f"Today ({today.strftime('%d %b')}): "
        f"{CALENDAR_EMOJI.get(today_status)} "
        f"{'*' + today_status.capitalize() + '*' if today_status else '_Not marked_'}\n\n"
        f"*Leave Balance:*\n"
        f"  Quota:     {balance['quota']} leaves/month\n"
        f"  Used:      {balance['used']}\n"
        f"  Remaining: *{balance['remaining']}*\n\n"
        f"*Month at a glance:*\n"
        f"{bar}\n"
        f"🟩 Present  🟨 Leave  🟦 Weekend  ⬜ Unmarked"
    )
    await update.message.reply_markdown(msg)


# ─────────────────────────────── /today (admin) ───────────────────────────────

async def cmd_today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not is_admin(user.id):
        await update.message.reply_text("⛔ This command is for admins only.")
        return

    today = date.today().isoformat()
    records = db.get_attendance_for_day(today)
    all_emps = db.get_all_employees()
    marked_ids = {r["name"] for r in records}

    lines = [f"📅 *Attendance for {date.today().strftime('%d %B %Y')}*\n"]

    present = [r for r in records if r["status"] == "present"]
    on_leave = [r for r in records if r["status"] == "leave"]

    if present:
        lines.append("✅ *Present:*")
        for r in present:
            lines.append(f"  • {r['name']}")

    if on_leave:
        lines.append("\n🏖️ *On Leave:*")
        for r in on_leave:
            lines.append(f"  • {r['name']}")

    unmarked = [e for e in all_emps if e["name"] not in marked_ids]
    if unmarked and date.today().weekday() < 5:
        lines.append("\n❓ *Not marked yet:*")
        for e in unmarked:
            lines.append(f"  • {e['name']}")

    lines.append(
        f"\n👥 Total: {len(all_emps)} employees | "
        f"✅ {len(present)} | 🏖️ {len(on_leave)} | ❓ {len(unmarked)}"
    )

    await update.message.reply_markdown("\n".join(lines))


# ─────────────────────────────── /summary (admin) ────────────────────────────

async def cmd_summary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not is_admin(user.id):
        await update.message.reply_text("⛔ This command is for admins only.")
        return

    today = date.today()
    summary = db.get_monthly_summary(today.year, today.month)

    if not summary:
        await update.message.reply_text("No employees registered yet.")
        return

    lines = [
        f"📊 *Monthly Summary — {MONTHS[today.month - 1]} {today.year}*\n",
        f"Working days elapsed: {summary[0]['working_days']}\n",
    ]

    for s in summary:
        lines.append(
            f"👤 *{s['name']}*\n"
            f"   ✅ Present: {s['present']}  "
            f"🏖️ Leave: {s['leave']}  "
            f"❓ Unmarked: {s['unmarked']}\n"
            f"   Leave balance: *{s['leave_remaining']}/{s['leave_quota']}* remaining\n"
        )

    await update.message.reply_markdown("\n".join(lines))


# ─────────────────────────────── Main ────────────────────────────────────────

def main():
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
        print("[ERROR] BOT_TOKEN is not set. Please edit your .env file.")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("mark", cmd_mark))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("today", cmd_today))
    app.add_handler(CommandHandler("summary", cmd_summary))
    app.add_handler(CallbackQueryHandler(handle_mark_callback, pattern="^mark:"))

    logger.info("Bot is running. Press Ctrl+C to stop.")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
