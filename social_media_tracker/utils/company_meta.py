"""
Company metadata: ticker → company name, sector, industry, asset type.
Primary source: yfinance .info (live).
Fallback: hardcoded table for the most common tickers.
"""
from __future__ import annotations

# Hardcoded fallback — covers ~150 popular tickers so the app works offline
# Format: ticker -> (company_name, sector, industry)
TICKER_META: dict[str, tuple[str, str, str]] = {
    # ── Technology ────────────────────────────────────────────────────────────
    "AAPL":  ("Apple Inc.",               "Technology",      "Consumer Electronics"),
    "MSFT":  ("Microsoft Corp.",          "Technology",      "Software – Infrastructure"),
    "NVDA":  ("NVIDIA Corp.",             "Technology",      "Semiconductors"),
    "AMD":   ("Advanced Micro Devices",   "Technology",      "Semiconductors"),
    "INTC":  ("Intel Corp.",              "Technology",      "Semiconductors"),
    "QCOM":  ("Qualcomm Inc.",            "Technology",      "Semiconductors"),
    "AVGO":  ("Broadcom Inc.",            "Technology",      "Semiconductors"),
    "TSM":   ("Taiwan Semiconductor",     "Technology",      "Semiconductors"),
    "ARM":   ("Arm Holdings",             "Technology",      "Semiconductors"),
    "MU":    ("Micron Technology",        "Technology",      "Semiconductors"),
    "SMCI":  ("Super Micro Computer",     "Technology",      "Computer Hardware"),
    "GOOGL": ("Alphabet Inc.",            "Technology",      "Internet Content & Info"),
    "META":  ("Meta Platforms",           "Technology",      "Internet Content & Info"),
    "AMZN":  ("Amazon.com Inc.",          "Technology",      "Internet Retail"),
    "NFLX":  ("Netflix Inc.",             "Technology",      "Entertainment"),
    "SHOP":  ("Shopify Inc.",             "Technology",      "Software – Application"),
    "CRM":   ("Salesforce Inc.",          "Technology",      "Software – Application"),
    "NOW":   ("ServiceNow Inc.",          "Technology",      "Software – Application"),
    "SNOW":  ("Snowflake Inc.",           "Technology",      "Software – Application"),
    "PLTR":  ("Palantir Technologies",    "Technology",      "Software – Application"),
    "CRWD":  ("CrowdStrike Holdings",     "Technology",      "Software – Infrastructure"),
    "NET":   ("Cloudflare Inc.",          "Technology",      "Software – Infrastructure"),
    "ZS":    ("Zscaler Inc.",             "Technology",      "Software – Infrastructure"),
    "DDOG":  ("Datadog Inc.",             "Technology",      "Software – Application"),
    "PANW":  ("Palo Alto Networks",       "Technology",      "Software – Infrastructure"),
    "ORCL":  ("Oracle Corp.",             "Technology",      "Software – Infrastructure"),
    "IBM":   ("IBM Corp.",                "Technology",      "IT Services"),
    "ACN":   ("Accenture plc",            "Technology",      "IT Services"),
    "AMAT":  ("Applied Materials",        "Technology",      "Semiconductor Equipment"),
    "LRCX":  ("Lam Research",             "Technology",      "Semiconductor Equipment"),
    "KLAC":  ("KLA Corp.",                "Technology",      "Semiconductor Equipment"),
    "MRVL":  ("Marvell Technology",       "Technology",      "Semiconductors"),
    "SPOT":  ("Spotify Technology",       "Technology",      "Internet Content & Info"),
    "UBER":  ("Uber Technologies",        "Technology",      "Software – Application"),
    "LYFT":  ("Lyft Inc.",                "Technology",      "Software – Application"),
    "SNAP":  ("Snap Inc.",                "Technology",      "Internet Content & Info"),
    "PINS":  ("Pinterest Inc.",           "Technology",      "Internet Content & Info"),
    "TWLO":  ("Twilio Inc.",              "Technology",      "Software – Application"),
    "U":     ("Unity Software",           "Technology",      "Software – Application"),
    "RBLX":  ("Roblox Corp.",             "Technology",      "Electronic Gaming & Multimedia"),
    "EA":    ("Electronic Arts",          "Technology",      "Electronic Gaming & Multimedia"),
    "TTWO":  ("Take-Two Interactive",     "Technology",      "Electronic Gaming & Multimedia"),
    "APP":   ("Applovin Corp.",           "Technology",      "Software – Application"),
    "SAMSF": ("Samsung Electronics",      "Technology",      "Consumer Electronics"),

    # ── Consumer / EV / Auto ─────────────────────────────────────────────────
    "TSLA":  ("Tesla Inc.",               "Consumer Cyclical","Auto Manufacturers"),
    "RIVN":  ("Rivian Automotive",        "Consumer Cyclical","Auto Manufacturers"),
    "LCID":  ("Lucid Group",              "Consumer Cyclical","Auto Manufacturers"),
    "NIO":   ("NIO Inc.",                 "Consumer Cyclical","Auto Manufacturers"),
    "XPEV":  ("XPeng Inc.",               "Consumer Cyclical","Auto Manufacturers"),
    "F":     ("Ford Motor Co.",           "Consumer Cyclical","Auto Manufacturers"),
    "GM":    ("General Motors",           "Consumer Cyclical","Auto Manufacturers"),
    "AMZN":  ("Amazon.com Inc.",          "Consumer Cyclical","Internet Retail"),
    "BABA":  ("Alibaba Group",            "Consumer Cyclical","Internet Retail"),
    "JD":    ("JD.com Inc.",              "Consumer Cyclical","Internet Retail"),
    "ABNB":  ("Airbnb Inc.",              "Consumer Cyclical","Travel Services"),
    "BKNG":  ("Booking Holdings",        "Consumer Cyclical","Travel Services"),
    "MAR":   ("Marriott International",   "Consumer Cyclical","Lodging"),
    "DIS":   ("Walt Disney Co.",          "Consumer Cyclical","Entertainment"),
    "NFLX":  ("Netflix Inc.",             "Consumer Cyclical","Entertainment"),

    # ── Financials ────────────────────────────────────────────────────────────
    "JPM":   ("JPMorgan Chase",           "Financial Services","Banks – Diversified"),
    "BAC":   ("Bank of America",          "Financial Services","Banks – Diversified"),
    "GS":    ("Goldman Sachs",            "Financial Services","Capital Markets"),
    "MS":    ("Morgan Stanley",           "Financial Services","Capital Markets"),
    "BLK":   ("BlackRock Inc.",           "Financial Services","Asset Management"),
    "V":     ("Visa Inc.",                "Financial Services","Credit Services"),
    "MA":    ("Mastercard Inc.",          "Financial Services","Credit Services"),
    "PYPL":  ("PayPal Holdings",          "Financial Services","Credit Services"),
    "SQ":    ("Block Inc.",               "Financial Services","Software – Application"),
    "HOOD":  ("Robinhood Markets",        "Financial Services","Capital Markets"),
    "COIN":  ("Coinbase Global",          "Financial Services","Capital Markets"),
    "SCHW":  ("Charles Schwab",           "Financial Services","Capital Markets"),
    "CME":   ("CME Group",                "Financial Services","Financial Data & Stock Exchanges"),
    "ICE":   ("Intercontinental Exchange","Financial Services","Financial Data & Stock Exchanges"),
    "AFRM":  ("Affirm Holdings",          "Financial Services","Credit Services"),
    "SOFI":  ("SoFi Technologies",        "Financial Services","Credit Services"),
    "NU":    ("Nu Holdings",              "Financial Services","Banks – Regional"),

    # ── Healthcare / Biotech ─────────────────────────────────────────────────
    "JNJ":   ("Johnson & Johnson",        "Healthcare",      "Drug Manufacturers"),
    "PFE":   ("Pfizer Inc.",              "Healthcare",      "Drug Manufacturers"),
    "MRK":   ("Merck & Co.",              "Healthcare",      "Drug Manufacturers"),
    "ABBV":  ("AbbVie Inc.",              "Healthcare",      "Drug Manufacturers"),
    "LLY":   ("Eli Lilly",               "Healthcare",      "Drug Manufacturers"),
    "NVO":   ("Novo Nordisk",             "Healthcare",      "Drug Manufacturers"),
    "AMGN":  ("Amgen Inc.",               "Healthcare",      "Drug Manufacturers"),
    "GILD":  ("Gilead Sciences",          "Healthcare",      "Drug Manufacturers"),
    "MRNA":  ("Moderna Inc.",             "Healthcare",      "Biotechnology"),
    "BNTX":  ("BioNTech SE",              "Healthcare",      "Biotechnology"),
    "REGN":  ("Regeneron Pharmaceuticals","Healthcare",      "Biotechnology"),
    "VRTX":  ("Vertex Pharmaceuticals",   "Healthcare",      "Biotechnology"),
    "ISRG":  ("Intuitive Surgical",       "Healthcare",      "Medical Devices"),
    "MDT":   ("Medtronic plc",            "Healthcare",      "Medical Devices"),
    "UNH":   ("UnitedHealth Group",       "Healthcare",      "Healthcare Plans"),
    "CVS":   ("CVS Health",               "Healthcare",      "Healthcare Plans"),

    # ── Energy ───────────────────────────────────────────────────────────────
    "XOM":   ("ExxonMobil Corp.",         "Energy",          "Oil & Gas Integrated"),
    "CVX":   ("Chevron Corp.",            "Energy",          "Oil & Gas Integrated"),
    "COP":   ("ConocoPhillips",           "Energy",          "Oil & Gas E&P"),
    "OXY":   ("Occidental Petroleum",     "Energy",          "Oil & Gas E&P"),
    "SLB":   ("SLB (Schlumberger)",       "Energy",          "Oil & Gas Equipment"),
    "NEE":   ("NextEra Energy",           "Energy",          "Utilities – Renewable"),
    "ENPH":  ("Enphase Energy",           "Energy",          "Solar"),
    "FSLR":  ("First Solar",              "Energy",          "Solar"),
    "PLUG":  ("Plug Power",               "Energy",          "Electrical Equipment"),

    # ── Communication / Media ────────────────────────────────────────────────
    "T":     ("AT&T Inc.",                "Communication",   "Telecom Services"),
    "VZ":    ("Verizon Communications",   "Communication",   "Telecom Services"),
    "TMUS":  ("T-Mobile US",              "Communication",   "Telecom Services"),
    "CMCSA": ("Comcast Corp.",            "Communication",   "Entertainment"),
    "WBD":   ("Warner Bros. Discovery",   "Communication",   "Entertainment"),
    "PARA":  ("Paramount Global",         "Communication",   "Entertainment"),

    # ── Industrials / Defense ────────────────────────────────────────────────
    "BA":    ("Boeing Co.",               "Industrials",     "Aerospace & Defense"),
    "LMT":   ("Lockheed Martin",          "Industrials",     "Aerospace & Defense"),
    "RTX":   ("RTX Corp.",                "Industrials",     "Aerospace & Defense"),
    "NOC":   ("Northrop Grumman",         "Industrials",     "Aerospace & Defense"),
    "GE":    ("GE Aerospace",             "Industrials",     "Aerospace & Defense"),
    "CAT":   ("Caterpillar Inc.",         "Industrials",     "Farm & Heavy Construction"),
    "DE":    ("Deere & Co.",              "Industrials",     "Farm & Heavy Construction"),

    # ── Consumer Staples / Retail ─────────────────────────────────────────────
    "WMT":   ("Walmart Inc.",             "Consumer Defensive","Discount Stores"),
    "COST":  ("Costco Wholesale",         "Consumer Defensive","Discount Stores"),
    "TGT":   ("Target Corp.",             "Consumer Defensive","Discount Stores"),
    "PG":    ("Procter & Gamble",         "Consumer Defensive","Household & Personal Products"),
    "KO":    ("Coca-Cola Co.",            "Consumer Defensive","Beverages – Non-Alcoholic"),
    "PEP":   ("PepsiCo Inc.",             "Consumer Defensive","Beverages – Non-Alcoholic"),
    "MCD":   ("McDonald's Corp.",         "Consumer Defensive","Restaurants"),
    "SBUX":  ("Starbucks Corp.",          "Consumer Defensive","Restaurants"),

    # ── Real Estate ───────────────────────────────────────────────────────────
    "AMT":   ("American Tower Corp.",     "Real Estate",     "REIT – Specialty"),
    "PLD":   ("Prologis Inc.",            "Real Estate",     "REIT – Industrial"),
    "SPG":   ("Simon Property Group",     "Real Estate",     "REIT – Retail"),

    # ── Crypto / Digital Assets ──────────────────────────────────────────────
    "BTC-USD":  ("Bitcoin",              "Crypto",          "Cryptocurrency"),
    "ETH-USD":  ("Ethereum",             "Crypto",          "Cryptocurrency"),
    "SOL-USD":  ("Solana",               "Crypto",          "Cryptocurrency"),
    "DOGE-USD": ("Dogecoin",             "Crypto",          "Cryptocurrency"),
    "XRP-USD":  ("XRP",                  "Crypto",          "Cryptocurrency"),
    "BNB-USD":  ("BNB",                  "Crypto",          "Cryptocurrency"),
    "ADA-USD":  ("Cardano",              "Crypto",          "Cryptocurrency"),
    "AVAX-USD": ("Avalanche",            "Crypto",          "Cryptocurrency"),
    "MATIC-USD":("Polygon",              "Crypto",          "Cryptocurrency"),
    "LINK-USD": ("Chainlink",            "Crypto",          "Cryptocurrency"),

    # ── Meme / High-volatility ────────────────────────────────────────────────
    "GME":   ("GameStop Corp.",           "Consumer Cyclical","Specialty Retail"),
    "AMC":   ("AMC Entertainment",        "Consumer Cyclical","Entertainment"),
    "BB":    ("BlackBerry Ltd.",          "Technology",      "Software – Infrastructure"),
    "BBBY":  ("Bed Bath & Beyond",        "Consumer Cyclical","Specialty Retail"),
}


def get_meta(ticker: str) -> tuple[str, str, str]:
    """Return (company_name, sector, industry) for a ticker. Falls back to yfinance."""
    if ticker in TICKER_META:
        return TICKER_META[ticker]

    # Try yfinance live lookup
    try:
        import yfinance as yf
        info = yf.Ticker(ticker).info
        name = info.get("longName") or info.get("shortName") or ticker
        sector = info.get("sector") or "Unknown"
        industry = info.get("industry") or "Unknown"
        return name, sector, industry
    except Exception:
        return ticker, "Unknown", "Unknown"


def get_sector_color(sector: str) -> str:
    """Return a consistent color for each sector (for HTML reports)."""
    colors = {
        "Technology":        "#3b82f6",
        "Consumer Cyclical": "#f59e0b",
        "Financial Services":"#10b981",
        "Healthcare":        "#ec4899",
        "Energy":            "#f97316",
        "Communication":     "#8b5cf6",
        "Industrials":       "#6b7280",
        "Consumer Defensive":"#84cc16",
        "Real Estate":       "#14b8a6",
        "Crypto":            "#eab308",
        "Unknown":           "#4b5563",
    }
    return colors.get(sector, "#4b5563")
