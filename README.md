# financial-mcp

A Model Context Protocol (MCP) server that gives Claude live access to financial market data — stock quotes, company fundamentals, peer comparisons, and news with sentiment analysis.

Built so AI products can answer financial questions with real, cited, up-to-date data instead of hallucinating numbers.

---

## Tools

| Tool | What it does |
|---|---|
| `get_stock_quote` | Live price, volume, 52-week range with market context |
| `get_company_fundamentals` | P/E, margins, ROE, debt ratio with sector benchmarks |
| `compare_peers` | Side-by-side comparison of 2–5 companies with standout highlights |
| `search_financial_news` | Recent headlines with per-article sentiment tagging |

---

## Design decisions

**Model-optimized output** — every tool returns structured plain text with context baked in, not raw JSON. Instead of `{ "pe_ratio": 28.4 }` the tool returns `"P/E ratio: 28.4x — above the Technology sector median of ~28x, market pricing in strong future growth"`. The model uses this directly without post-processing.

**Differentiated TTL caching** — data is cached based on how frequently it actually changes:
- Stock quotes: 60 seconds
- News: 15 minutes
- Fundamentals: 1 hour

**Per-source rate limiting** — sliding window rate limiter tuned to each API's constraints. yfinance is capped at 30 calls/min, Newsdata.io at 5 calls/min to stay within the free tier.

**Graceful degradation** — every tool returns a human-readable error with actionable guidance. No stack traces reach the model.

---

## Setup

**Prerequisites:** Python 3.10+, Claude Desktop

**1. Clone and create virtual environment**
```bash
git clone https://github.com/yourusername/financial-mcp
cd financial-mcp
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS/Linux
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Get free API keys**
- Newsdata.io — [newsdata.io](https://newsdata.io) (200 req/day free)
- Finnhub — [finnhub.io](https://finnhub.io) (free tier)

**4. Configure environment**
```bash
cp .env.example .env
# Add your API keys to .env
```

**5. Connect to Claude Desktop**

Add to `%APPDATA%\Claude\claude_desktop_config.json` (Windows):
```json
{
  "mcpServers": {
    "financial-mcp": {
      "command": "C:\\path\\to\\financial-mcp\\venv\\Scripts\\python.exe",
      "args": ["-m", "src.server"],
      "cwd": "C:\\path\\to\\financial-mcp",
      "env": {
        "PYTHONPATH": "C:\\path\\to\\financial-mcp"
      }
    }
  }
}
```

Restart Claude Desktop. You should see the financial-mcp tools available.

---

## Example prompts

- *"What's Apple's current stock price?"*
- *"Give me a fundamental analysis of Tesla"*
- *"Compare Apple, Microsoft and Google side by side"*
- *"Why has Nvidia's stock been moving lately?"*
- *"Is the sentiment around Amazon positive or negative right now?"*

---

## Data sources

- **Market data:** Yahoo Finance via `yfinance`
- **News & sentiment:** Newsdata.io
- **Fundamentals:** Yahoo Finance via `yfinance`

---

## What's deliberately not built

- Portfolio tracking — auth complexity would dilute the core value
- Price predictions — not appropriate for an MCP data tool
- Trade execution — regulatory and security scope

---

## Project structure
```
src/
├── server.py          # MCP server, tool registration and routing
├── tools/
│   ├── quote.py       # get_stock_quote
│   ├── fundamentals.py # get_company_fundamentals
│   ├── peers.py       # compare_peers
│   └── news.py        # search_financial_news
└── utils/
    ├── cache.py        # TTL cache with per-type expiry
    ├── rate_limiter.py # Sliding window rate limiter
    └── formatter.py    # Model-friendly output formatting + sentiment tagger
```