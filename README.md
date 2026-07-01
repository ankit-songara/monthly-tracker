# Monthly Tracker

A personal expense tracker you run entirely from Telegram. Text the bot in
plain English, everything is stored in a local SQLite file, and an offline
HTML dashboard shows the numbers. No server, no cloud, no paid apps.

## How it works

1. You message your Telegram bot things like `spent 500 on ola`.
2. `bot.py` parses the message (`parser.py`), guesses the category, and
   stores it in `tracker.db` (`db.py`).
3. After every message the bot regenerates `data.js` (`export.py`), which
   `dashboard.html` reads via a plain `<script src="data.js">` tag.
4. You open `dashboard.html` by double-clicking it — no server needed.

Nothing ever leaves your machine. The bot token lives only in `config.json`
and is never written into `data.js` or the dashboard.

## Setup (5 steps)

1. **Get a token from BotFather.** In Telegram, message
   [@BotFather](https://t.me/BotFather), send `/newbot`, and follow the
   prompts. Copy the token it gives you.
2. **Fill in `config.json`.** Paste the token into `telegram_token`, and
   adjust `currency`, `monthlyBudget`, and the per-category `budgets` to
   match your life.
3. **Install the dependency.**
   ```
   pip install python-telegram-bot
   ```
4. **Run the bot.**
   ```
   python bot.py
   ```
   Leave it running (on your PC, a Raspberry Pi, or any machine you control).
5. **Open `dashboard.html`** in your browser (just double-click it). It
   updates itself every time you log a new entry — refresh the page to see
   the latest numbers.

## Example messages

```
spent 500 on ola
swiggy 420 dinner
1.5k myntra shirt
2l invested in mutual funds
got salary 75000
rs 500 electricity bill
₹500 netflix
500rs zomato
paid 1,250 for gym membership
cashback 150 received
```

Amounts understood: `500`, `1,250`, `1.5k` (=1500), `2l` (=200000), `rs 500`,
`₹500`, `500rs`.

## Bot commands

- `/start` — welcome + quick examples
- `/help` — full usage reference
- `/total` — this month's spend vs budget, with a progress bar
- `/budget` — per-category caps and current spend
- `/undo` — deletes the last entry you logged

## Customizing categories & keywords

Open `parser.py` and edit `CATEGORY_KEYWORDS` (which words map to which
category) and `INCOME_KEYWORDS` (which words mean "this is income, not a
spend"). Both are plain Python dicts/lists — no special syntax to learn.

## Customizing currency & budgets

Edit `config.json`:

```json
{
  "telegram_token": "...",
  "currency": "₹",
  "monthlyBudget": 40000,
  "budgets": { "travel": 3000, "food": 6000, ... }
}
```

Change `"currency"` to `"$"`, `"€"`, etc. and add/remove keys under
`"budgets"` to match whatever categories you use in `parser.py`.

## Files

| File             | Purpose                                              |
|------------------|-------------------------------------------------------|
| `parser.py`      | Message → `{amount, category, note, type}`             |
| `db.py`          | SQLite storage (`tracker.db`)                          |
| `export.py`      | DB + config → `data.js` for the dashboard              |
| `bot.py`         | Telegram bot glue                                      |
| `config.json`    | Token, currency, budgets (never shipped to the browser)|
| `dashboard.html` | Self-contained offline dashboard                       |
| `data.js`        | Generated automatically — don't edit by hand           |
| `tracker.db`     | Generated automatically — your data lives here         |

If you open `dashboard.html` before ever running the bot, it shows sample
data so you can preview the design immediately.
