"""Read SQLite + config.json, write data.js for the offline dashboard."""

import json
import os
from datetime import datetime

import db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
DATA_JS_PATH = os.path.join(BASE_DIR, "data.js")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def export_data():
    config = load_config()
    rows = db.all_rows()

    # Never expose the bot token to the browser file.
    public_config = {
        "currency": config.get("currency", "₹"),
        "monthlyBudget": config.get("monthlyBudget", 0),
        "budgets": config.get("budgets", {}),
        "generatedAt": datetime.now().isoformat(timespec="seconds"),
    }

    txns = [
        {
            "id": r["id"],
            "date": r["date"],
            "category": r["category"],
            "amount": r["amount"],
            "note": r["note"],
            "type": r["type"],
        }
        for r in rows
    ]

    with open(DATA_JS_PATH, "w", encoding="utf-8") as f:
        f.write("window.EXPENSE_DATA = ")
        json.dump(txns, f, ensure_ascii=False, indent=2)
        f.write(";\nwindow.EXPENSE_CONFIG = ")
        json.dump(public_config, f, ensure_ascii=False, indent=2)
        f.write(";\n")

    return DATA_JS_PATH


if __name__ == "__main__":
    path = export_data()
    print(f"Wrote {path}")
