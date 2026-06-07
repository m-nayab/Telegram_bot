# AttendTrack — Setup Guide

## Files in this folder

```
work2/
├── bot.py           # Telegram bot (employee-facing)
├── app.py           # Flask admin dashboard (admin-facing)
├── database.py      # Shared SQLite database logic
├── .env             # Configuration (bot token, admin IDs, etc.)
├── requirements.txt # Python dependencies
├── attendance.db    # Auto-created SQLite database
├── writeup.md       # Task write-up
└── templates/
    └── index.html   # Admin dashboard web UI
```

## Step 1 — Get a Telegram Bot Token

1. Open Telegram and search for **@BotFather**
2. Send `/newbot` and follow the prompts
3. Copy the token it gives you (looks like `123456:ABCdef...`)

## Step 2 — Find your Telegram User ID

1. Search for **@userinfobot** on Telegram
2. Send it any message — it will reply with your user ID (a number like `987654321`)

## Step 3 — Configure .env

Open `.env` and fill in your values:

```
BOT_TOKEN=123456:ABCdef...          ← paste your bot token here
ADMIN_IDS=987654321                 ← your Telegram user ID (comma-separated for multiple admins)
ADMIN_SECRET=admin123               ← password for the web dashboard
DASHBOARD_PORT=5000
```

## Step 4 — Install dependencies

```bash
pip install -r requirements.txt --trusted-host pypi.org --trusted-host files.pythonhosted.org
```

## Step 5 — Run the bot

Open a terminal window and run:
```bash
python bot.py
```

## Step 6 — Run the admin dashboard

Open a **second** terminal window and run:
```bash
python app.py
```

Then open your browser and go to: **http://localhost:5000**

Login with your `ADMIN_SECRET` (default: `admin123`)

## How employees use it

1. They search for your bot on Telegram and send `/start`
2. Every morning they send `/mark` → tap ✅ Present or 🏖️ On Leave
3. They can type `/status` anytime to see their leave balance

## Admin commands (in Telegram)

| Command | What it does |
|---|---|
| `/today` | Live snapshot of today's attendance |
| `/summary` | Full monthly summary for all employees |

## Admin web dashboard

- **Today tab** — cards showing each employee's status + leave balance
- **Monthly Summary tab** — full table with present/leave/unmarked counts and leave bars
- **Override button** — correct any attendance record manually
