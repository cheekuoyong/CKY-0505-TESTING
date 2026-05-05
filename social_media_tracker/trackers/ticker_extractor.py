import re
from collections import Counter
from trackers.base_tracker import Post

# Common false-positive single-letter/noise tickers to skip
SKIP_TICKERS = {
    "A", "I", "IT", "IS", "BE", "DO", "GO", "MY", "SO", "TO",
    "OR", "IF", "ON", "IN", "AN", "AT", "UP", "AM", "BY",
    "FOR", "ETF", "IPO", "CEO", "CFO", "US", "EU", "UK",
    "USD", "GDP", "FED", "SEC", "IMF", "TA", "RS", "DD",
    "DM", "RT", "PM", "ATH", "ATL",
}

# Map common name mentions → ticker (expands beyond cashtags)
NAME_TO_TICKER = {
    "apple": "AAPL", "nvidia": "NVDA", "nvda": "NVDA",
    "tesla": "TSLA", "microsoft": "MSFT", "amazon": "AMZN",
    "google": "GOOGL", "alphabet": "GOOGL", "meta": "META",
    "netflix": "NFLX", "coinbase": "COIN", "palantir": "PLTR",
    "amd": "AMD", "intel": "INTC", "qualcomm": "QCOM",
    "shopify": "SHOP", "spotify": "SPOT", "uber": "UBER",
    "airbnb": "ABNB", "robinhood": "HOOD", "rivian": "RIVN",
    "lucid": "LCID", "nio": "NIO", "xpeng": "XPEV",
    "bitcoin": "BTC-USD", "ethereum": "ETH-USD", "btc": "BTC-USD",
    "eth": "ETH-USD", "solana": "SOL-USD", "sol": "SOL-USD",
    "dogecoin": "DOGE-USD", "doge": "DOGE-USD",
    "gamestop": "GME", "gme": "GME", "amc": "AMC",
    "blackrock": "BLK", "jpmorgan": "JPM", "goldman": "GS",
    "arm": "ARM", "snowflake": "SNOW", "crowdstrike": "CRWD",
    "openai": None,   # private
    "spacex": None,   # private
}


def extract_tickers_from_post(post: Post) -> list[str]:
    """Extract stock tickers mentioned in a post via cashtags and name mapping."""
    found = set()
    text = post.text

    # Cashtag: $TICKER (1-5 uppercase letters, optionally -USD for crypto)
    cashtags = re.findall(r"\$([A-Z]{1,5}(?:-USD)?)\b", text)
    for t in cashtags:
        if t not in SKIP_TICKERS:
            found.add(t)

    # Name → ticker (case-insensitive word boundary)
    lower = text.lower()
    for name, ticker in NAME_TO_TICKER.items():
        if ticker is None:
            continue
        if re.search(r"\b" + re.escape(name) + r"\b", lower):
            found.add(ticker)

    return list(found)


def extract_all_tickers(posts: list[Post]) -> dict[str, list[Post]]:
    """Return mapping of ticker → posts that mention it."""
    ticker_posts: dict[str, list[Post]] = {}
    for post in posts:
        tickers = extract_tickers_from_post(post)
        for ticker in tickers:
            ticker_posts.setdefault(ticker, []).append(post)
    return ticker_posts
