# Attendance Tracking System — Write-Up

## (a) Problems with the Current WhatsApp Poll System

**From the employee's perspective:**
1. **No confirmation of receipt.** After responding to a poll, employees have no way to verify their response was counted. If the admin misses it, there is no record.
2. **Easy to forget.** A WhatsApp message gets buried under other chats quickly. There is no reminder, no deadline, and no feedback if you forget to mark.
3. **No self-service visibility.** Employees cannot check how many leaves they have used or how many remain. They must ask the admin, creating unnecessary back-and-forth.

**From the admin's perspective:**
1. **Fully manual and error-prone.** Counting responses in a chat history at month-end is tedious and unreliable. Missed messages and edited responses introduce errors.
2. **No real-time visibility.** The admin has no live snapshot of who is in or out on any given day.
3. **No audit trail.** WhatsApp chats can be deleted or lost. There is no permanent structured record.
4. **No automated leave tracking.** The admin must manually calculate each employee's leave balance across 10 people every month.
5. **Scales poorly.** Adding even 2-3 more employees makes the manual process substantially harder.

---

## (b) Solution Designed

### Architecture

**1. A Telegram Bot (employee-facing)**
Employees interact with a bot in Telegram. Every working day they type `/mark` and tap one button: ✅ Present or 🏖️ On Leave. The entire interaction takes under 5 seconds — no login, no new app.

Employees type `/status` at any time to instantly see:
- Today's marked status
- Leaves used and remaining this month
- A visual calendar bar of the full month

**2. A Web Admin Dashboard (admin-facing)**
A password-protected web dashboard gives the admin a live view of:
- Today's attendance snapshot (present, on leave, not marked)
- Full monthly summary table with per-employee counts
- Leave balance bars for each employee
- Manual override to correct any record

### Why These Choices?

| Decision | Rationale |
|---|---|
| Telegram bot | No new install needed. Inline buttons make marking a 1-tap action. |
| SQLite database | Zero-config, file-based. Sufficient for 10 employees. |
| Flask dashboard | Lightweight, runs on any machine. No cloud dependency. |
| 4 leaves/month, no carryover | Matches the specification. Enforced automatically. |
| Weekend auto-detection | Bot detects Saturday/Sunday and skips the prompt automatically. |

### What This Solves

- Marking attendance takes **under 5 seconds** — one command, one button tap
- Employees see **leave balance instantly** with /status
- Admin has a **real-time dashboard** — no manual counting ever again
- All records stored permanently in a **structured database**
- Admin can **override** any record from the dashboard
