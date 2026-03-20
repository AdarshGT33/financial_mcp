import yfinance as yf
from src.utils.formatter import fmt_currency, fmt_percent, fmt_number
from src.utils.cache import cache, TTL_FUNDAMENTALS
from src.utils.rate_limiter import yfinance_limiter


def _interpret_pe(pe: float, sector: str) -> str:
    """Give context to a P/E ratio based on rough sector norms."""
    sector_medians = {
        "Technology": 28,
        "Financial Services": 14,
        "Healthcare": 22,
        "Consumer Cyclical": 20,
        "Energy": 12,
        "Utilities": 16,
        "Real Estate": 18,
        "Communication Services": 20,
        "Consumer Defensive": 20,
        "Industrials": 20,
        "Basic Materials": 15,
    }
    median = sector_medians.get(sector, 20)

    if pe < median * 0.75:
        return f"below the {sector or 'market'} median of ~{median}x — potentially undervalued or facing headwinds"
    elif pe > median * 1.5:
        return f"well above the {sector or 'market'} median of ~{median}x — market pricing in strong future growth"
    else:
        return f"roughly in line with the {sector or 'market'} median of ~{median}x"


def _interpret_debt_equity(de: float) -> str:
    if de < 0.3:
        return "very low — conservatively financed"
    elif de < 1.0:
        return "moderate — healthy balance"
    elif de < 2.0:
        return "elevated — worth monitoring"
    else:
        return "high — significant leverage"


def _interpret_margin(margin: float) -> str:
    if margin >= 0.25:
        return "excellent"
    elif margin >= 0.15:
        return "strong"
    elif margin >= 0.08:
        return "average"
    elif margin >= 0:
        return "thin"
    else:
        return "negative — company is currently unprofitable"


async def get_company_fundamentals(ticker: str) -> str:
    ticker = ticker.upper().strip()
    cache_key = f"fundamentals:{ticker}"

    cached = cache.get(cache_key)
    if cached:
        return cached + "\n[cached]"

    if not yfinance_limiter.is_allowed():
        wait = yfinance_limiter.seconds_until_next()
        return (
            f"Rate limit reached for market data. "
            f"Please wait {wait:.0f} seconds before retrying."
        )

    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        if not info or not info.get("longName"):
            return (
                f"Could not retrieve fundamentals for '{ticker}'. "
                f"Verify the ticker symbol is correct."
            )

        company_name = info.get("longName") or info.get("shortName") or ticker
        sector = info.get("sector", "")
        industry = info.get("industry", "")
        currency = info.get("currency", "USD")

        # Valuation
        pe = info.get("trailingPE") or info.get("forwardPE")
        pe_type = "trailing" if info.get("trailingPE") else "forward"
        pb = info.get("priceToBook")
        ps = info.get("priceToSalesTrailing12Months")

        # Profitability
        profit_margin = info.get("profitMargins")
        operating_margin = info.get("operatingMargins")
        roe = info.get("returnOnEquity")
        roa = info.get("returnOnAssets")

        # Growth
        revenue = info.get("totalRevenue")
        revenue_growth = info.get("revenueGrowth")
        earnings_growth = info.get("earningsGrowth")
        eps = info.get("trailingEps")

        # Financial health
        debt_equity = info.get("debtToEquity")
        current_ratio = info.get("currentRatio")
        free_cashflow = info.get("freeCashflow")

        lines = [
            f"{company_name} ({ticker}) — Fundamentals",
        ]

        if sector or industry:
            lines.append(f"Sector: {sector}" + (f" / {industry}" if industry else ""))

        lines.append("")
        lines.append("VALUATION")

        if pe:
            context = _interpret_pe(pe, sector)
            lines.append(f"  P/E ratio ({pe_type}): {pe:.1f}x — {context}")
        else:
            lines.append("  P/E ratio: N/A (company may be unprofitable)")

        if pb:
            lines.append(f"  Price-to-book: {pb:.2f}x")
        if ps:
            lines.append(f"  Price-to-sales: {ps:.2f}x")

        lines.append("")
        lines.append("PROFITABILITY")

        if profit_margin is not None:
            lines.append(f"  Net margin: {fmt_percent(profit_margin * 100)} — {_interpret_margin(profit_margin)}")
        if operating_margin is not None:
            lines.append(f"  Operating margin: {fmt_percent(operating_margin * 100)}")
        if roe is not None:
            lines.append(f"  Return on equity: {fmt_percent(roe * 100)}")
        if roa is not None:
            lines.append(f"  Return on assets: {fmt_percent(roa * 100)}")
        if eps is not None:
            lines.append(f"  EPS (trailing): {fmt_currency(eps, currency)}")

        lines.append("")
        lines.append("GROWTH")

        if revenue:
            lines.append(f"  Revenue (TTM): {fmt_currency(revenue, currency)}")
        if revenue_growth is not None:
            lines.append(f"  Revenue growth (YoY): {fmt_percent(revenue_growth * 100)}")
        if earnings_growth is not None:
            lines.append(f"  Earnings growth (YoY): {fmt_percent(earnings_growth * 100)}")

        lines.append("")
        lines.append("FINANCIAL HEALTH")

        if debt_equity is not None:
            lines.append(f"  Debt-to-equity: {debt_equity:.2f} — {_interpret_debt_equity(debt_equity / 100)}")
        if current_ratio is not None:
            cr_context = "healthy" if current_ratio >= 1.5 else ("adequate" if current_ratio >= 1.0 else "tight — liabilities exceed short-term assets")
            lines.append(f"  Current ratio: {current_ratio:.2f} — {cr_context}")
        if free_cashflow:
            lines.append(f"  Free cash flow: {fmt_currency(free_cashflow, currency)}")

        result = "\n".join(lines)
        cache.set(cache_key, result, TTL_FUNDAMENTALS)
        return result

    except Exception as e:
        return (
            f"Error fetching fundamentals for '{ticker}': {str(e)}. "
            f"Please try again."
        )