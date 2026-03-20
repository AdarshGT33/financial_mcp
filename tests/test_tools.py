# test_phase5.py
import asyncio
import time
from src.tools.quote import get_stock_quote
from src.utils.cache import cache

async def main():
    print("=== First call (live) ===")
    result1 = await get_stock_quote("AAPL")
    print(result1)

    print("\n=== Second call (should be cached) ===")
    result2 = await get_stock_quote("AAPL")
    print(result2)

    assert "[cached]" in result2, "Cache is not working!"
    print("\nCache working correctly.")

    print("\n=== Cache stats ===")
    print(cache.stats())

asyncio.run(main())