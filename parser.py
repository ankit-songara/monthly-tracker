"""Turn a plain-English message into {amount, category, note, type}."""

import re

# Edit these lists to teach the parser new merchants/keywords.
CATEGORY_KEYWORDS = {
    "travel": [
        "ola", "uber", "rapido", "metro", "auto", "taxi", "cab", "train",
        "irctc", "flight", "indigo", "petrol", "diesel", "fuel", "bus", "toll",
    ],
    "food": [
        "swiggy", "zomato", "chai", "tea", "coffee", "dinner", "lunch",
        "breakfast", "restaurant", "cafe", "snack", "dominos", "pizza",
        "biryani", "food",
    ],
    "groceries": [
        "blinkit", "zepto", "instamart", "bigbasket", "dmart", "grocery",
        "groceries", "vegetables", "milk",
    ],
    "clothes": [
        "myntra", "ajio", "shirt", "jeans", "clothes", "clothing", "dress",
        "shoes", "footwear", "zara", "trousers", "kurta",
    ],
    "rent": ["rent", "landlord", "house rent"],
    "bills": [
        "electricity", "water bill", "wifi", "broadband", "recharge",
        "mobile bill", "gas bill", "bill", "dth",
    ],
    "luxuries": [
        "netflix", "gym", "movie", "spotify", "hotstar", "prime video",
        "pvr", "bookmyshow", "subscription", "party", "pub", "bar",
    ],
    "investments": [
        "sip", "etf", "stocks", "stock", "mutual fund", "mf", "invested",
        "investment", "zerodha", "groww", "crypto", "gold",
    ],
    "health": [
        "pharmacy", "medicine", "doctor", "hospital", "clinic", "medical",
        "health", "apollo",
    ],
    "education": [
        "course", "udemy", "book", "books", "tuition", "fees", "school",
        "college", "exam",
    ],
    "other": [],
}

INCOME_KEYWORDS = [
    "salary", "refund", "cashback", "received", "credited", "reimbursement",
    "bonus", "dividend", "interest earned",
]

FILLER_WORDS = {
    "spent", "spend", "paid", "payment", "pay", "for", "on", "of", "the",
    "a", "an", "to", "at", "in", "got", "received", "receive", "credited",
    "credit", "rs", "rs.", "inr", "txn", "transaction", "via", "using",
    "through", "with", "₹",
}

_SPECIAL_AMOUNT_PATTERNS = [
    (re.compile(r"(\d+(?:\.\d+)?)\s*k\b", re.IGNORECASE), 1000),
    (re.compile(r"(\d+(?:\.\d+)?)\s*(?:lakhs?|lac|l)\b", re.IGNORECASE), 100000),
    (re.compile(r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)", re.IGNORECASE), 1),
    (re.compile(r"([\d,]+(?:\.\d+)?)\s*(?:₹|rs\.?|inr)\b", re.IGNORECASE), 1),
]
_PLAIN_NUMBER_PATTERN = re.compile(r"([\d,]+(?:\.\d+)?)")


def _find_amount(text):
    for regex, multiplier in _SPECIAL_AMOUNT_PATTERNS:
        m = regex.search(text)
        if m:
            return float(m.group(1).replace(",", "")) * multiplier, m.span()

    matches = list(_PLAIN_NUMBER_PATTERN.finditer(text))
    if matches:
        m = matches[-1]
        return float(m.group(1).replace(",", "")), m.span()

    return None, None


def _has_keyword(text_lower, keyword):
    return re.search(r"\b" + re.escape(keyword) + r"\b", text_lower) is not None


def _detect_type(text_lower):
    for kw in INCOME_KEYWORDS:
        if _has_keyword(text_lower, kw):
            return "income"
    return "expense"


def _detect_category(text_lower):
    for category, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if _has_keyword(text_lower, kw):
                return category
    return "other"


def _extract_note(original_text, amount_span):
    if amount_span is None:
        remainder = original_text
    else:
        start, end = amount_span
        remainder = original_text[:start] + " " + original_text[end:]

    words = remainder.split()
    kept = [w for w in words if w.lower().strip(".,!") not in FILLER_WORDS]
    return " ".join(kept).strip(" ,.-")


def parse(message):
    text = message.strip()
    text_lower = text.lower()

    amount, span = _find_amount(text)
    is_income = _detect_type(text_lower)
    category = "income" if is_income == "income" else _detect_category(text_lower)
    note = _extract_note(text, span)

    return {
        "amount": amount,
        "category": category,
        "note": note,
        "type": is_income,
    }


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    samples = [
        "spent 500 on ola",
        "swiggy 420 dinner",
        "1.5k myntra shirt",
        "2l invested in mutual funds",
        "got salary 75000",
        "rs 500 electricity bill",
        "₹500 netflix",
        "500rs zomato",
        "paid 1,250 for gym membership",
        "cashback 150 received",
    ]
    for s in samples:
        print(f"{s!r:45} -> {parse(s)}")
