def fmt_currency(value, currency="USD") -> str:
    if value is None:
        return "N/A"
    if currency == "USD":
        if abs(value) >= 1_000_000_000:
            return f"${value / 1_000_000_000:.2f}B"
        if abs(value) >= 1_000_000:
            return f"${value / 1_000_000:.2f}M"
        return f"${value:,.2f}"
    return f"{value:,.2f} {currency}"


def fmt_percent(value) -> str:
    if value is None:
        return "N/A"
    return f"{value:+.2f}%"


def fmt_number(value) -> str:
    if value is None:
        return "N/A"
    if abs(value) >= 1_000_000_000:
        return f"{value / 1_000_000_000:.2f}B"
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"
    return f"{value:,.0f}"


def safe_get(d: dict, *keys, default=None):
    """Safely get a nested value from a dict."""
    for key in keys:
        if not isinstance(d, dict):
            return default
        d = d.get(key, default)
    return d

POSITIVE_WORDS = {
    "surge", "soar", "jump", "rally", "gain", "rise", "beat", "exceed",
    "record", "growth", "profit", "upgrade", "buyback", "dividend",
    "strong", "outperform", "bullish", "breakthrough", "acquisition",
    "partnership", "launch", "expand", "revenue", "wins", "high"
}

NEGATIVE_WORDS = {
    "fall", "drop", "plunge", "crash", "loss", "miss", "below", "cut",
    "downgrade", "layoff", "recall", "lawsuit", "investigation", "decline",
    "weak", "bearish", "bankruptcy", "debt", "warning", "risk", "low",
    "sell", "dump", "concern", "disappoints", "slump", "tumble", "fraud"
}


def tag_sentiment(text: str) -> tuple[str, str]:
    """
    Returns (label, emoji_free_indicator) based on word frequency.
    label: 'positive', 'negative', or 'neutral'
    indicator: [+], [-], or [~]
    """
    if not text:
        return "neutral", "[~]"

    words = text.lower().split()
    pos_hits = sum(1 for w in words if w.strip(".,!?") in POSITIVE_WORDS)
    neg_hits = sum(1 for w in words if w.strip(".,!?") in NEGATIVE_WORDS)

    if pos_hits > neg_hits:
        return "positive", "[+]"
    elif neg_hits > pos_hits:
        return "negative", "[-]"
    else:
        return "neutral", "[~]"