"""
Fetches real-time and historical price data via yfinance.
Used to enrich buzz signals with actual market context.
"""
from __future__ import annotations
import warnings
from datetime import datetime, timedelta
from typing import Optional

warnings.filterwarnings("ignore", category=FutureWarning)


def fetch_price_data(ticker: str, period_days: int = 30) -> dict:
    """
    Returns a dict with current price, volume, % change, and simple
    technical signals (RSI approximation, above/below 20-day MA).
    Returns {} on any failure (network, unknown ticker, etc.)
    """
    try:
        import yfinance as yf
        import pandas as pd
    except ImportError:
        return {"error": "yfinance not installed"}

    try:
        tk = yf.Ticker(ticker)
        hist = tk.history(period=f"{period_days}d", auto_adjust=True)
        if hist.empty:
            return {}

        closes = hist["Close"]
        volumes = hist["Volume"]
        current = float(closes.iloc[-1])
        prev = float(closes.iloc[-2]) if len(closes) > 1 else current
        week_ago = float(closes.iloc[-6]) if len(closes) >= 6 else float(closes.iloc[0])
        month_ago = float(closes.iloc[0])

        ma20 = float(closes.tail(20).mean()) if len(closes) >= 20 else float(closes.mean())
        avg_vol_10 = float(volumes.tail(10).mean()) if len(volumes) >= 10 else float(volumes.mean())
        latest_vol = float(volumes.iloc[-1])

        # Simple RSI (14-period)
        rsi = _calc_rsi(closes)

        # Recent candles for context
        recent = []
        for idx in closes.tail(7).index:
            row = hist.loc[idx]
            recent.append({
                "date": idx.strftime("%Y-%m-%d"),
                "close": round(float(row["Close"]), 4),
                "volume": int(row["Volume"]),
            })

        # Company metadata from yfinance
        try:
            info = tk.info
            company_name = info.get("longName") or info.get("shortName") or ticker
            sector = info.get("sector") or ""
            industry = info.get("industry") or ""
            market_cap = info.get("marketCap")
        except Exception:
            company_name, sector, industry, market_cap = ticker, "", "", None

        return {
            "ticker": ticker,
            "company_name": company_name,
            "sector": sector,
            "industry": industry,
            "market_cap": market_cap,
            "current_price": round(current, 4),
            "change_1d_pct": round((current - prev) / prev * 100, 2),
            "change_1w_pct": round((current - week_ago) / week_ago * 100, 2),
            "change_1m_pct": round((current - month_ago) / month_ago * 100, 2),
            "volume_latest": int(latest_vol),
            "volume_avg_10d": int(avg_vol_10),
            "volume_ratio": round(latest_vol / avg_vol_10, 2) if avg_vol_10 else 0,
            "ma20": round(ma20, 4),
            "above_ma20": current > ma20,
            "rsi_14": rsi,
            "recent_candles": recent,
        }
    except Exception as e:
        return {"error": str(e)}


def _calc_rsi(closes, period: int = 14) -> Optional[float]:
    if len(closes) < period + 1:
        return None
    deltas = closes.diff().dropna()
    gain = deltas.clip(lower=0).tail(period).mean()
    loss = (-deltas.clip(upper=0)).tail(period).mean()
    if loss == 0:
        return 100.0
    rs = gain / loss
    return round(float(100 - 100 / (1 + rs)), 1)


def fetch_multiple(tickers: list[str], period_days: int = 30) -> dict[str, dict]:
    results = {}
    for ticker in tickers:
        results[ticker] = fetch_price_data(ticker, period_days)
    return results
