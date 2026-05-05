#!/usr/bin/env python3
"""
Stock Screening Demo — runs the full pipeline with finance-focused mock posts.
Uses REAL price data from Yahoo Finance (internet required for prices).

Usage:
    python demo_stocks.py              # full screen with real prices
    python demo_stocks.py --no-prices  # skip price fetch (offline)
"""

import argparse
import sys
from pathlib import Path
from datetime import datetime, timezone, timedelta

sys.path.insert(0, str(Path(__file__).parent))

from trackers.base_tracker import Post
from analyzer import StockScreener
from utils import StockReporter


def make_finance_posts() -> list[Post]:
    """Mock posts from finance accounts across all three platforms."""
    now = datetime.now(timezone.utc)
    return [
        # ── X posts ──────────────────────────────────────────────────────────
        Post(platform="X", account="chamath", post_id="x1",
             text="$NVDA is becoming the infrastructure of the AI era. Every data center upgrade is a tailwind. This is a multi-year hold. #AI #Semiconductors",
             created_at=now - timedelta(hours=3),
             likes=18400, comments=2100, shares=5200, views=890000,
             url="https://x.com/chamath/status/x1",
             hashtags=["AI", "Semiconductors"], mentions=[]),

        Post(platform="X", account="chamath", post_id="x2",
             text="The $TSLA bear case is getting weaker. Energy storage alone could be a $500B business. Full self-driving optionality on top. Accumulating.",
             created_at=now - timedelta(hours=20),
             likes=12100, comments=3400, shares=2800, views=610000,
             url="https://x.com/chamath/status/x2",
             hashtags=[], mentions=[]),

        Post(platform="X", account="unusual_whales", post_id="x3",
             text="🚨 Unusual options activity detected on $PLTR — massive call sweep, 60-day expiry, bullish sentiment. Smart money loading? #OptionsFlow #PLTR",
             created_at=now - timedelta(hours=1),
             likes=8900, comments=1200, shares=4100, views=340000,
             url="https://x.com/unusual_whales/status/x3",
             hashtags=["OptionsFlow", "PLTR"], mentions=[]),

        Post(platform="X", account="unusual_whales", post_id="x4",
             text="$AMD options sweep — $180 calls for March. Volume 3x normal. Someone knows something about the AI chip market? 🤔 #AMD #OptionsActivity",
             created_at=now - timedelta(hours=5),
             likes=6700, comments=900, shares=3200, views=280000,
             url="https://x.com/unusual_whales/status/x4",
             hashtags=["AMD", "OptionsActivity"], mentions=[]),

        Post(platform="X", account="elonmusk", post_id="x5",
             text="Tesla energy division is massively undervalued by the market. Wait until you see Q3 Megapack numbers. $TSLA",
             created_at=now - timedelta(hours=8),
             likes=52000, comments=8900, shares=12000, views=4200000,
             url="https://x.com/elonmusk/status/x5",
             hashtags=[], mentions=[]),

        Post(platform="X", account="elonmusk", post_id="x6",
             text="Nvidia's dominance in AI training chips is real. $NVDA is the shovel seller in a gold rush and Jensen knows it.",
             created_at=now - timedelta(days=1, hours=2),
             likes=38000, comments=5600, shares=9100, views=3100000,
             url="https://x.com/elonmusk/status/x6",
             hashtags=[], mentions=[]),

        Post(platform="X", account="jimcramer", post_id="x7",
             text="I'm telling you $COIN is a buy here. Crypto regulation clarity is coming and Coinbase is best positioned. Don't sleep on it. #Crypto #COIN",
             created_at=now - timedelta(hours=14),
             likes=3200, comments=4800, shares=1100, views=190000,
             url="https://x.com/jimcramer/status/x7",
             hashtags=["Crypto", "COIN"], mentions=[]),

        Post(platform="X", account="wallstreetbets", post_id="x8",
             text="$HOOD to the moon 🚀🚀 Robinhood options revenue is PRINTING. Retail trading is BACK. This thing goes to $30 easy. YOLO calls loaded. #HOOD #WSB",
             created_at=now - timedelta(hours=2),
             likes=14200, comments=5600, shares=3800, views=520000,
             url="https://x.com/wallstreetbets/status/x8",
             hashtags=["HOOD", "WSB"], mentions=[]),

        Post(platform="X", account="wallstreetbets", post_id="x9",
             text="$GME is coiling for another squeeze. Short interest still elevated, float is tiny. Apes strong together 🦍 #GME #ShortSqueeze",
             created_at=now - timedelta(hours=6),
             likes=19800, comments=7200, shares=5100, views=780000,
             url="https://x.com/wallstreetbets/status/x9",
             hashtags=["GME", "ShortSqueeze"], mentions=[]),

        # ── Instagram posts ───────────────────────────────────────────────────
        Post(platform="Instagram", account="therealinvestorguy", post_id="ig1",
             text="NVIDIA is not just a GPU company anymore. It's the backbone of the AI revolution. $NVDA targets raised by 5 analysts this week 📈\n#NVDA #StockMarket #InvestSmart #AI #TechStocks",
             created_at=now - timedelta(hours=6),
             likes=42100, comments=1800, views=0,
             url="https://www.instagram.com/p/ig1/", media_type="image",
             hashtags=["NVDA", "StockMarket", "InvestSmart", "AI", "TechStocks"], mentions=[]),

        Post(platform="Instagram", account="stockmarketmoolah", post_id="ig2",
             text="Palantir ($PLTR) just landed ANOTHER government contract. The AI data platform play is real. This is still early innings 🎯\n#PLTR #Palantir #GrowthStocks #AI",
             created_at=now - timedelta(hours=10),
             likes=18700, comments=890, views=0,
             url="https://www.instagram.com/p/ig2/", media_type="image",
             hashtags=["PLTR", "Palantir", "GrowthStocks", "AI"], mentions=[]),

        Post(platform="Instagram", account="stockmarketmoolah", post_id="ig3",
             text="AMD vs NVDA — which semiconductor stock wins the next 12 months? Drop your pick below 👇\n#AMD #NVDA #Semiconductors #StockPick",
             created_at=now - timedelta(days=1),
             likes=31400, comments=2600, views=0,
             url="https://www.instagram.com/p/ig3/", media_type="image",
             hashtags=["AMD", "NVDA", "Semiconductors", "StockPick"], mentions=[]),

        # ── Threads posts ─────────────────────────────────────────────────────
        Post(platform="Threads", account="chamath_threads", post_id="th1",
             text="Everyone is talking about AI but nobody is pricing in the power infrastructure buildout correctly. $NVDA, $AMD, and the hyperscalers all need more power. Look at utility stocks too.",
             created_at=now - timedelta(hours=4),
             likes=9800, comments=1400,
             url="https://www.threads.net/@chamath/post/th1", media_type="text",
             hashtags=[], mentions=[]),

        Post(platform="Threads", account="finance_guru", post_id="th2",
             text="Tesla $TSLA Q2 delivery numbers beat. The bears are getting squeezed again. EV adoption curve is not slowing. Add on dips.",
             created_at=now - timedelta(hours=12),
             likes=6200, comments=880,
             url="https://www.threads.net/@finance_guru/post/th2", media_type="text",
             hashtags=[], mentions=[]),

        Post(platform="Threads", account="retail_investor", post_id="th3",
             text="Robinhood ($HOOD) just hit 2M options traders. The platform is stickier than people think. Revenue model is solid now. Watching for a breakout above $20.",
             created_at=now - timedelta(hours=7),
             likes=4100, comments=520,
             url="https://www.threads.net/@retail_investor/post/th3", media_type="text",
             hashtags=[], mentions=[]),
    ]


def main():
    parser = argparse.ArgumentParser(description="Stock Screening Demo")
    parser.add_argument("--no-prices", action="store_true", help="Skip Yahoo Finance price fetch")
    args = parser.parse_args()

    fetch_prices = not args.no_prices

    print("Stock Screening Demo — Social Buzz + Market Data\n")
    if fetch_prices:
        print("Fetching real-time price data from Yahoo Finance...")
    else:
        print("Running in offline mode (no price data)")

    posts = make_finance_posts()
    print(f"Loaded {len(posts)} mock posts from {len({p.platform for p in posts})} platforms\n")

    screener = StockScreener(posts, fetch_prices=fetch_prices, price_days=30)
    signals = screener.screen()

    if not signals:
        print("No tickers found in posts.")
        return

    reporter = StockReporter(output_dir="reports")
    reporter.print_screening(signals, posts=posts)

    json_path = reporter.save_json(signals)
    html_path = reporter.save_html(signals, posts=posts)
    print(f"JSON: {json_path}")
    print(f"HTML: {html_path}")
    print("\nOpen the HTML report in your browser for the full dashboard.")
    print("\n⚠  Not financial advice — DYOR.")


if __name__ == "__main__":
    main()
