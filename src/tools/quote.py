import yfinance as yf
from src.utils.formatter import fmt_currency, fmt_percent, fmt_number
from src.utils.cache import cache, TTL_QUOTE
from src.utils.rate_limiter import yfinance_limiter


async def get_stock_quote(ticker: str) -> str:
    ticker = ticker.upper().strip()
    cache_key = f"quote:{ticker}"

    # Return cached result if fresh
    cached = cache.get(cache_key)
    if cached:
        return cached + "\n[cached]"

    # Rate limit check
    if not yfinance_limiter.is_allowed():
        wait = yfinance_limiter.seconds_until_next()
        return (
            f"Rate limit reached for market data. "
            f"Please wait {wait:.0f} seconds before retrying."
        )

    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        if not info or info.get("regularMarketPrice") is None and info.get("currentPrice") is None:
            return (
                f"Could not retrieve data for ticker '{ticker}'. "
                f"Please verify the symbol is correct. For Indian stocks use the format 'RELIANCE.NS'."
            )

        price = info.get("currentPrice") or info.get("regularMarketPrice")
        prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose")
        currency = info.get("currency", "USD")

        if price and prev_close:
            change = price - prev_close
            change_pct = (change / prev_close) * 100
            direction = "up" if change >= 0 else "down"
            change_str = f"{direction} {fmt_currency(abs(change), currency)} ({fmt_percent(change_pct)}) today"
        else:
            change_str = "change data unavailable"

        market_cap = info.get("marketCap")
        volume = info.get("volume") or info.get("regularMarketVolume")
        avg_volume = info.get("averageVolume")
        week_52_high = info.get("fiftyTwoWeekHigh")
        week_52_low = info.get("fiftyTwoWeekLow")
        day_high = info.get("dayHigh") or info.get("regularMarketDayHigh")
        day_low = info.get("dayLow") or info.get("regularMarketDayLow")
        company_name = info.get("longName") or info.get("shortName") or ticker
        exchange = info.get("exchange", "")
        sector = info.get("sector", "")

        volume_context = ""
        if volume and avg_volume and avg_volume > 0:
            vol_ratio = volume / avg_volume
            if vol_ratio > 1.5:
                volume_context = f" (unusually high — {vol_ratio:.1f}x average)"
            elif vol_ratio < 0.5:
                volume_context = f" (unusually low — {vol_ratio:.1f}x average)"

        position_context = ""
        if week_52_high and week_52_low and price:
            range_size = week_52_high - week_52_low
            if range_size > 0:
                position = ((price - week_52_low) / range_size) * 100
                if position >= 80:
                    position_context = " — near 52-week high"
                elif position <= 20:
                    position_context = " — near 52-week low"

        lines = [
            f"{company_name} ({ticker})" + (f" — {exchange}" if exchange else ""),
            f"Price: {fmt_currency(price, currency)}, {change_str}",
            f"Today's range: {fmt_currency(day_low, currency)} – {fmt_currency(day_high, currency)}",
            f"52-week range: {fmt_currency(week_52_low, currency)} – {fmt_currency(week_52_high, currency)}{position_context}",
            f"Volume: {fmt_number(volume)}{volume_context}",
            f"Market cap: {fmt_currency(market_cap, currency)}",
        ]

        if sector:
            lines.append(f"Sector: {sector}")

        result = "\n".join(lines)
        cache.set(cache_key, result, TTL_QUOTE)
        return result

    except Exception as e:
        return (
            f"Error fetching quote for '{ticker}': {str(e)}. "
            f"This may be a temporary issue with the data provider. Please try again."
        )