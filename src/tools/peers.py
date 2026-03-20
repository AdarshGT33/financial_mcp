import yfinance as yf
import asyncio
from src.utils.formatter import fmt_currency, fmt_percent, fmt_number
from src.utils.cache import cache, TTL_PEERS
from src.utils.rate_limiter import yfinance_limiter


async def _fetch_peer_data(ticker: str) -> dict:
    """Fetch essential metrics for one ticker."""
    tickers = [t.upper().strip() for t in tickers]
    cache_key = f"peers:{':'.join(sorted(tickers))}"

    cached = cache.get(cache_key)
    if cached:
        return cached + "\n[cached]"

    if not yfinance_limiter.is_allowed():
        wait = yfinance_limiter.seconds_until_next()
        return f"Rate limit reached. Please wait {wait:.0f} seconds before retrying."

    try:
        info = yf.Ticker(ticker).info
        if not info:
            return {"ticker": ticker, "error": "No data returned"}

        price = info.get("currentPrice") or info.get("regularMarketPrice")
        prev_close = info.get("previousClose")
        change_pct = None
        if price and prev_close:
            change_pct = ((price - prev_close) / prev_close) * 100

        return {
            "ticker": ticker,
            "name": info.get("shortName") or ticker,
            "currency": info.get("currency", "USD"),
            "price": price,
            "change_pct": change_pct,
            "market_cap": info.get("marketCap"),
            "pe": info.get("trailingPE") or info.get("forwardPE"),
            "revenue": info.get("totalRevenue"),
            "profit_margin": info.get("profitMargins"),
            "revenue_growth": info.get("revenueGrowth"),
            "debt_equity": info.get("debtToEquity"),
            "sector": info.get("sector", ""),
        }
    except Exception as e:
        return {"ticker": ticker, "error": str(e)}


async def compare_peers(tickers: list[str]) -> str:
    tickers = [t.upper().strip() for t in tickers]

    if len(tickers) < 2:
        return "Please provide at least 2 tickers to compare."
    if len(tickers) > 5:
        return "Please provide at most 5 tickers to compare."

    # Fetch all tickers concurrently
    tasks = [_fetch_peer_data(t) for t in tickers]
    results = await asyncio.gather(*tasks)

    # Separate successful from failed
    successful = [r for r in results if "error" not in r]
    failed = [r for r in results if "error" in r]

    if not successful:
        return "Could not retrieve data for any of the provided tickers. Please verify the symbols."

    # Build comparison table as readable text
    col_width = 18
    header_col = 22

    def row(label, values):
        return f"  {label:<{header_col}}" + "".join(f"{v:<{col_width}}" for v in values)

    names = [r["name"][:16] for r in successful]
    ticker_row = [r["ticker"] for r in successful]

    lines = [
        "PEER COMPARISON",
        "",
        f"  {'':>{header_col}}" + "".join(f"{t:<{col_width}}" for t in ticker_row),
        f"  {'Company':<{header_col}}" + "".join(f"{n:<{col_width}}" for n in names),
        "-" * (header_col + 4 + col_width * len(successful)),
    ]

    # Price & performance
    lines.append("  MARKET")
    lines.append(row(
        "Price",
        [fmt_currency(r["price"], r["currency"]) for r in successful]
    ))
    lines.append(row(
        "Today's change",
        [fmt_percent(r["change_pct"]) if r["change_pct"] is not None else "N/A" for r in successful]
    ))
    lines.append(row(
        "Market cap",
        [fmt_currency(r["market_cap"], r["currency"]) for r in successful]
    ))

    lines.append("")
    lines.append("  VALUATION & GROWTH")
    lines.append(row(
        "P/E ratio",
        [f"{r['pe']:.1f}x" if r["pe"] else "N/A" for r in successful]
    ))
    lines.append(row(
        "Revenue (TTM)",
        [fmt_currency(r["revenue"], r["currency"]) for r in successful]
    ))
    lines.append(row(
        "Revenue growth",
        [fmt_percent(r["revenue_growth"] * 100) if r["revenue_growth"] is not None else "N/A" for r in successful]
    ))

    lines.append("")
    lines.append("  PROFITABILITY")
    lines.append(row(
        "Net margin",
        [fmt_percent(r["profit_margin"] * 100) if r["profit_margin"] is not None else "N/A" for r in successful]
    ))
    lines.append(row(
        "Debt-to-equity",
        [f"{r['debt_equity']:.1f}" if r["debt_equity"] is not None else "N/A" for r in successful]
    ))

    # Highlight standouts
    lines.append("")
    lines.append("STANDOUTS")

    # Highest revenue growth
    growth_data = [(r["ticker"], r["revenue_growth"]) for r in successful if r["revenue_growth"] is not None]
    if growth_data:
        best = max(growth_data, key=lambda x: x[1])
        worst = min(growth_data, key=lambda x: x[1])
        lines.append(f"  Fastest growing:  {best[0]} ({fmt_percent(best[1] * 100)} revenue growth)")
        if worst[0] != best[0]:
            lines.append(f"  Slowest growing:  {worst[0]} ({fmt_percent(worst[1] * 100)} revenue growth)")

    # Best margin
    margin_data = [(r["ticker"], r["profit_margin"]) for r in successful if r["profit_margin"] is not None]
    if margin_data:
        best_margin = max(margin_data, key=lambda x: x[1])
        lines.append(f"  Best margin:      {best_margin[0]} ({fmt_percent(best_margin[1] * 100)} net margin)")

    # Lowest P/E (value)
    pe_data = [(r["ticker"], r["pe"]) for r in successful if r["pe"] and r["pe"] > 0]
    if pe_data:
        lowest_pe = min(pe_data, key=lambda x: x[1])
        lines.append(f"  Lowest P/E:       {lowest_pe[0]} ({lowest_pe[1]:.1f}x — relatively cheaper on earnings)")

    if failed:
        lines.append("")
        lines.append(f"Note: Could not fetch data for: {', '.join(r['ticker'] for r in failed)}")

    result = "\n".join(lines)
    cache.set(cache_key, result, TTL_PEERS)
    return result