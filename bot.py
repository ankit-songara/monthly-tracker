"""Telegram bot: plain text -> parse -> store -> re-export -> confirm."""

import json
import os
from datetime import datetime

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import db
import export
import parser

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

CATEGORY_LABELS = {
    "travel": "Travel",
    "food": "Food",
    "groceries": "Groceries",
    "clothes": "Clothes",
    "rent": "Rent",
    "bills": "Bills",
    "luxuries": "Luxuries",
    "investments": "Investments",
    "health": "Health",
    "education": "Education",
    "other": "Other",
    "income": "Income",
}


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def format_inr(amount, currency="₹"):
    n = int(round(amount))
    sign = "-" if n < 0 else ""
    s = str(abs(n))
    if len(s) <= 3:
        grouped = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        parts = []
        while len(rest) > 2:
            parts.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.insert(0, rest)
        grouped = ",".join(parts) + "," + last3
    return f"{sign}{currency}{grouped}"


def progress_bar(spent, budget, width=10):
    if budget <= 0:
        return "░" * width
    ratio = min(spent / budget, 1.5)
    filled = min(width, round(ratio * width))
    return "▓" * filled + "░" * (width - filled)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "> monthly-tracker online_\n\n"
        "Text me spends in plain English:\n"
        '  "spent 500 on ola"\n'
        '  "swiggy 420 dinner"\n'
        '  "1.5k myntra shirt"\n'
        '  "got salary 75000"\n\n'
        "Commands: /total /budget /undo /help"
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "HOW TO LOG\n"
        "Just text naturally, e.g.\n"
        "  spent 500 on ola\n"
        "  swiggy 420 dinner\n"
        "  1.5k myntra shirt\n"
        "  2l invested in mutual funds\n"
        "  got salary 75000\n\n"
        "Amounts understood: 500 | 1,250 | 1.5k | 2l | rs 500 | ₹500 | 500rs\n\n"
        "COMMANDS\n"
        "/total  - this month vs budget\n"
        "/budget - per-category caps\n"
        "/undo   - remove the last entry\n"
        "/help   - this message"
    )


async def total_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    config = load_config()
    currency = config.get("currency", "₹")
    budget = config.get("monthlyBudget", 0)
    month = datetime.now().strftime("%Y-%m")
    spent = db.month_total(month)
    pct = (spent / budget * 100) if budget else 0
    bar = progress_bar(spent, budget)
    remaining = budget - spent
    await update.message.reply_text(
        f"MONTH TOTAL — {month}\n"
        f"[{bar}] {pct:.0f}%\n"
        f"Spent:     {format_inr(spent, currency)}\n"
        f"Budget:    {format_inr(budget, currency)}\n"
        f"{'Over by ' if remaining < 0 else 'Remaining: '}{format_inr(abs(remaining), currency)}"
    )


async def budget_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    config = load_config()
    currency = config.get("currency", "₹")
    budgets = config.get("budgets", {})
    month = datetime.now().strftime("%Y-%m")
    rows = db.all_rows()
    spent_by_cat = {}
    for r in rows:
        if r["type"] != "expense" or r["date"][:7] != month:
            continue
        spent_by_cat[r["category"]] = spent_by_cat.get(r["category"], 0) + r["amount"]

    lines = ["BUDGETS & CAPS", ""]
    for cat, cap in budgets.items():
        spent = spent_by_cat.get(cat, 0)
        bar = progress_bar(spent, cap)
        flag = " ⚠ OVER" if spent > cap else ""
        label = CATEGORY_LABELS.get(cat, cat.title())
        lines.append(
            f"{label:<12} [{bar}] {format_inr(spent, currency)}/{format_inr(cap, currency)}{flag}"
        )
    await update.message.reply_text("\n".join(lines))


async def undo_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    row = db.undo_last(chat_id)
    export.export_data()
    if row is None:
        await update.message.reply_text("Nothing to undo.")
        return
    config = load_config()
    currency = config.get("currency", "₹")
    await update.message.reply_text(
        f"Undone: {format_inr(row['amount'], currency)} on {row['category']} "
        f"({row['note'] or 'no note'})"
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    chat_id = update.effective_chat.id
    parsed = parser.parse(text)

    if parsed["amount"] is None:
        await update.message.reply_text(
            'Couldn\'t find an amount in that. Try something like "spent 500 on ola".'
        )
        return

    db.add(
        amount=parsed["amount"],
        category=parsed["category"],
        note=parsed["note"],
        type_=parsed["type"],
        chat_id=chat_id,
    )
    export.export_data()

    config = load_config()
    currency = config.get("currency", "₹")
    month = datetime.now().strftime("%Y-%m")
    spent = db.month_total(month)
    budget = config.get("monthlyBudget", 0)
    pct = (spent / budget * 100) if budget else 0
    bar = progress_bar(spent, budget)

    label = CATEGORY_LABELS.get(parsed["category"], parsed["category"].title())
    verb = "Logged income" if parsed["type"] == "income" else "Logged"
    note_part = f" — {parsed['note']}" if parsed["note"] else ""
    await update.message.reply_text(
        f"{verb}: {format_inr(parsed['amount'], currency)} [{label}]{note_part}\n"
        f"Month: [{bar}] {pct:.0f}% of {format_inr(budget, currency)}"
    )


def main():
    config = load_config()
    token = config.get("telegram_token", "")
    if not token or token.startswith("PUT_YOUR"):
        raise SystemExit(
            "Set telegram_token in config.json (get one from @BotFather) before running the bot."
        )

    db.init_db()
    export.export_data()

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("total", total_cmd))
    app.add_handler(CommandHandler("budget", budget_cmd))
    app.add_handler(CommandHandler("undo", undo_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Bot running. Press Ctrl+C to stop.")
    app.run_polling()


if __name__ == "__main__":
    main()
