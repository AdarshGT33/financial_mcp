from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import asyncio

from dotenv import load_dotenv
from src.tools.quote import get_stock_quote
from src.tools.fundamentals import get_company_fundamentals
from src.tools.peers import compare_peers
from src.tools.news import search_financial_news


load_dotenv()


app = Server("financial_mcp")


@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="get_stock_quote",
            description=(
                "Retrieves the current stock price and key trading metrics for a given ticker symbol. "
                "Use this when the user asks about a stock's current price, trading volume, daily range, "
                "or 52-week performance. Always call this before discussing a company's current market position. "
                "Returns price, change, volume, 52-week high/low, and market cap with context."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "ticker": {
                        "type": "string",
                        "description": "Stock ticker symbol in uppercase, e.g. AAPL, MSFT, RELIANCE.NS for Indian stocks"
                    }
                },
                "required": ["ticker"]
            }
        ),
        Tool(
            name="get_company_fundamentals",
            description=(
                "Retrieves fundamental financial metrics for a company: P/E ratio, revenue, profit margins, "
                "debt-to-equity, EPS, and ROE. Use this when the user wants to evaluate a company's financial "
                "health, compare valuation, or understand business performance. Not for price or trading data — "
                "use get_stock_quote for that."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "ticker": {
                        "type": "string",
                        "description": "Stock ticker symbol in uppercase, e.g. GOOGL, TSLA"
                    }
                },
                "required": ["ticker"]
            }
        ),
        Tool(
            name="compare_peers",
            description=(
                "Compares key financial metrics side-by-side for 2 to 5 companies. "
                "Use this when the user wants to benchmark companies against each other — "
                "e.g. 'compare Apple and Microsoft', 'which is a better investment, X or Y', "
                "or 'how does Tesla stack up against legacy automakers'. "
                "Prefer this over calling get_stock_quote multiple times when 2+ tickers are mentioned. "
                "Returns a structured comparison of price, P/E, market cap, revenue, margins, "
                "and automatically highlights the standout performer in each category."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "tickers": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of 2 to 5 ticker symbols to compare, e.g. ['AAPL', 'MSFT', 'GOOGL']",
                        "minItems": 2,
                        "maxItems": 5
                    }
                },
                "required": ["tickers"]
            }
        ),
        Tool(
            name="search_financial_news",
            description=(
                "Fetches recent news articles about a company or financial topic, with a sentiment tag "
                "(positive, negative, neutral) on each article. Use this when the user asks what's happening "
                "with a stock, why a price moved, or wants market context around a company. "
                "Always pair with get_stock_quote when explaining price movements."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Company name or financial topic to search, e.g. 'Apple earnings' or 'Federal Reserve rate decision'"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Number of articles to return, between 1 and 10. Default is 5.",
                        "default": 5,
                        "minimum": 1,
                        "maximum": 10
                    }
                },
                "required": ["query"]
            }
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    if name == "get_stock_quote":
        result = await get_stock_quote(arguments["ticker"])
    elif name == "get_company_fundamentals":
        result = await get_company_fundamentals(arguments["ticker"])
    elif name == "compare_peers":
        result = await compare_peers(arguments["tickers"])
    elif name == "search_financial_news":
        result = await search_financial_news(
            arguments["query"],
            arguments.get("limit", 5)
        )
    else:
        result = f"Unknown tool: {name}"

    return [TextContent(type="text", text=result)]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())