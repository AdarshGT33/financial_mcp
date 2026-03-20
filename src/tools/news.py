import httpx
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from src.utils.formatter import tag_sentiment

load_dotenv()


def _format_date(date_str: str) -> str:
    """Convert API date string to readable format."""
    if not date_str:
        return "Unknown date"
    try:
        dt = datetime.strptime(date_str[:19], "%Y-%m-%d %H:%M:%S")
        now = datetime.utcnow()
        diff = now - dt

        if diff.days == 0:
            hours = diff.seconds // 3600
            if hours == 0:
                minutes = diff.seconds // 60
                return f"{minutes}m ago"
            return f"{hours}h ago"
        elif diff.days == 1:
            return "Yesterday"
        elif diff.days < 7:
            return f"{diff.days} days ago"
        else:
            return dt.strftime("%b %d, %Y")
    except Exception:
        return date_str[:10]


async def search_financial_news(query: str, limit: int = 5) -> str:
    api_key = os.getenv("NEWSDATA_API_KEY")

    if not api_key:
        return (
            "NEWSDATA_API_KEY is not set. "
            "Get a free key at newsdata.io and add it to your .env file."
        )

    limit = max(1, min(limit, 10))

    cache_key = f"news:{query.lower().strip()}:{limit}"

    cached = cache.get(cache_key)
    if cached:
        return cached + "\n[cached]"

    if not newsdata_limiter.is_allowed():
        wait = newsdata_limiter.seconds_until_next()
        return (
            f"News API rate limit reached. "
            f"Please wait {wait:.0f} seconds before retrying."
        )

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                "https://newsdata.io/api/1/news",
                params={
                    "apikey": api_key,
                    "q": query,
                    "language": "en",
                    "category": "business",
                    "size": limit,
                }
            )

        if response.status_code == 401:
            return "Invalid Newsdata API key. Please check your .env file."

        if response.status_code == 429:
            return (
                "Newsdata API rate limit reached. "
                "Free tier allows 200 requests/day. Try again later."
            )

        if response.status_code != 200:
            return f"News API returned status {response.status_code}. Please try again."

        data = response.json()

        if data.get("status") != "success":
            return f"News API error: {data.get('message', 'Unknown error')}"

        articles = data.get("results", [])

        if not articles:
            return (
                f"No recent news found for '{query}'. "
                f"Try a broader search term, e.g. the company name instead of ticker symbol."
            )

        # Sentiment summary across all articles
        sentiments = []
        lines = [
            f"NEWS: {query.upper()}",
            f"Found {len(articles)} article(s)",
            "",
        ]

        for i, article in enumerate(articles, 1):
            title = article.get("title", "No title")
            source = article.get("source_id", "Unknown source")
            pub_date = _format_date(article.get("pubDate", ""))
            description = article.get("description") or ""
            link = article.get("link", "")

            # Tag sentiment on title + description combined
            sentiment_label, sentiment_indicator = tag_sentiment(
                f"{title} {description}"
            )
            sentiments.append(sentiment_label)

            lines.append(f"{i}. {sentiment_indicator} {title}")
            lines.append(f"   {source} — {pub_date}")

            if description:
                # Truncate description to keep output clean
                desc_short = description[:180].strip()
                if len(description) > 180:
                    desc_short += "..."
                lines.append(f"   {desc_short}")

            if link:
                lines.append(f"   {link}")

            lines.append("")

        # Overall sentiment summary
        pos_count = sentiments.count("positive")
        neg_count = sentiments.count("negative")
        neu_count = sentiments.count("neutral")

        if pos_count > neg_count and pos_count > neu_count:
            overall = "mostly positive — recent coverage is favorable"
        elif neg_count > pos_count and neg_count > neu_count:
            overall = "mostly negative — recent coverage raises concerns"
        elif pos_count == neg_count and pos_count > 0:
            overall = "mixed — coverage is split between positive and negative signals"
        else:
            overall = "neutral — no strong directional sentiment in recent coverage"

        lines.append(
            f"SENTIMENT SUMMARY: {overall} "
            f"([+] {pos_count}  [-] {neg_count}  [~] {neu_count})"
        )

        result = "\n".join(lines)
        cache.set(cache_key, result, TTL_NEWS)
        return result

    except httpx.TimeoutException:
        return (
            f"Request timed out while fetching news for '{query}'. "
            f"The news API may be slow. Please try again."
        )
    except Exception as e:
        return f"Error fetching news for '{query}': {str(e)}"