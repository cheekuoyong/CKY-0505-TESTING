"""
Stock Screener — combines social buzz signals with price data
to score each mentioned ticker for bull-run potential.

Bull Score (0–100) weights:
  - Mention velocity / count          25 pts
  - Social sentiment (positive tone)  20 pts
  - Engagement weight                 15 pts
  - Cross-platform consensus          10 pts
  - Price momentum (1w, 1m change)    15 pts
  - Volume spike vs 10-day avg        10 pts
  - RSI zone (30-60 = healthy run)     5 pts
"""

from __future__ import annotations
import math
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from trackers.base_tracker import Post
from trackers.ticker_extractor import extract_all_tickers


@dataclass
class TickerSignal:
    ticker: str
    company_name: str = ""
    sector: str = ""
    industry: str = ""
    mention_count: int = 0
    platforms: set = field(default_factory=set)
    # Which accounts mentioned this ticker
    mentioned_by: dict = field(default_factory=dict)   # {platform: [accounts]}
    total_engagement: int = 0
    avg_engagement: float = 0.0
    sentiment_score: float = 0.0      # -1.0 to 1.0
    sentiment_label: str = "neutral"
    posts: list = field(default_factory=list)
    price: dict = field(default_factory=dict)
    bull_score: float = 0.0
    signals: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class StockScreener:
    def __init__(self, posts: list[Post], fetch_prices: bool = True, price_days: int = 30):
        self.posts = posts
        self.fetch_prices = fetch_prices
        self.price_days = price_days

    def screen(self) -> list[TickerSignal]:
        ticker_posts = extract_all_tickers(self.posts)
        if not ticker_posts:
            return []

        signals = {}
        for ticker, posts in ticker_posts.items():
            sig = self._build_signal(ticker, posts)
            signals[ticker] = sig

        # Enrich with company metadata
        from utils.company_meta import get_meta
        for ticker, sig in signals.items():
            name, sector, industry = get_meta(ticker)
            sig.company_name = name
            sig.sector = sector
            sig.industry = industry

        # Optionally enrich with price data
        if self.fetch_prices:
            from utils.price_fetcher import fetch_multiple
            price_data = fetch_multiple(list(signals.keys()), self.price_days)
            for ticker, sig in signals.items():
                sig.price = price_data.get(ticker, {})
                # If yfinance returned name/sector, prefer those
                pd = sig.price
                if pd.get("company_name") and sig.company_name == ticker:
                    sig.company_name = pd["company_name"]
                if pd.get("sector") and sig.sector == "Unknown":
                    sig.sector = pd["sector"]
                    sig.industry = pd.get("industry", sig.industry)

        # Score each ticker
        for sig in signals.values():
            self._compute_bull_score(sig)

        return sorted(signals.values(), key=lambda s: s.bull_score, reverse=True)

    # ------------------------------------------------------------------ #
    #  Build signal from posts                                            #
    # ------------------------------------------------------------------ #
    def _build_signal(self, ticker: str, posts: list[Post]) -> TickerSignal:
        sig = TickerSignal(ticker=ticker, posts=posts)
        sig.mention_count = len(posts)
        sig.platforms = {p.platform for p in posts}
        sig.total_engagement = sum(p.engagement for p in posts)
        sig.avg_engagement = sig.total_engagement / len(posts) if posts else 0

        # Track which accounts mentioned this ticker
        by_platform: dict[str, set] = defaultdict(set)
        for p in posts:
            by_platform[p.platform].add(p.account)
        sig.mentioned_by = {plat: sorted(accts) for plat, accts in by_platform.items()}

        # Sentiment via textblob
        try:
            from textblob import TextBlob
            polarities = [TextBlob(p.text).sentiment.polarity for p in posts if p.text.strip()]
            if polarities:
                avg = sum(polarities) / len(polarities)
                sig.sentiment_score = round(avg, 3)
                sig.sentiment_label = (
                    "bullish" if avg > 0.15 else
                    "bearish" if avg < -0.1 else
                    "neutral"
                )
        except ImportError:
            pass

        return sig

    # ------------------------------------------------------------------ #
    #  Compute bull score                                                  #
    # ------------------------------------------------------------------ #
    def _compute_bull_score(self, sig: TickerSignal):
        score = 0.0
        signals = []
        warnings = []

        # 1. Mention count (25 pts) — log scale
        mention_pts = min(25, math.log1p(sig.mention_count) / math.log1p(20) * 25)
        score += mention_pts
        if sig.mention_count >= 5:
            signals.append(f"High mention volume ({sig.mention_count} posts)")

        # 2. Sentiment (20 pts)
        if sig.sentiment_label == "bullish":
            score += 20
            signals.append("Positive social sentiment")
        elif sig.sentiment_label == "neutral":
            score += 8
        else:
            warnings.append("Bearish/negative social sentiment")

        # 3. Engagement weight (15 pts)
        engagement_pts = min(15, math.log1p(sig.avg_engagement) / math.log1p(50000) * 15)
        score += engagement_pts
        if sig.avg_engagement > 10000:
            signals.append(f"High avg engagement ({int(sig.avg_engagement):,})")

        # 4. Cross-platform consensus (10 pts)
        n_platforms = len(sig.platforms)
        score += {1: 3, 2: 7, 3: 10}.get(n_platforms, 10)
        if n_platforms > 1:
            signals.append(f"Mentioned on {n_platforms} platforms: {', '.join(sorted(sig.platforms))}")

        price = sig.price
        if price and "error" not in price and price.get("current_price"):
            # 5. Price momentum (15 pts)
            w1 = price.get("change_1w_pct", 0)
            m1 = price.get("change_1m_pct", 0)
            if w1 > 5:
                score += 8
                signals.append(f"+{w1:.1f}% this week")
            elif w1 > 2:
                score += 4
            elif w1 < -10:
                warnings.append(f"{w1:.1f}% weekly — sharp drop")
            if m1 > 15:
                score += 7
                signals.append(f"+{m1:.1f}% this month")
            elif m1 > 5:
                score += 3
            elif m1 < -20:
                warnings.append(f"{m1:.1f}% monthly — significant drawdown")

            # 6. Volume spike (10 pts)
            vol_ratio = price.get("volume_ratio", 1)
            if vol_ratio >= 3:
                score += 10
                signals.append(f"Volume spike {vol_ratio:.1f}x above 10-day avg")
            elif vol_ratio >= 2:
                score += 7
                signals.append(f"Elevated volume {vol_ratio:.1f}x avg")
            elif vol_ratio >= 1.5:
                score += 4

            # 7. RSI zone (5 pts)
            rsi = price.get("rsi_14")
            if rsi is not None:
                if 35 <= rsi <= 60:
                    score += 5
                    signals.append(f"RSI {rsi} — healthy momentum zone")
                elif rsi > 75:
                    warnings.append(f"RSI {rsi} — potentially overbought")
                elif rsi < 30:
                    score += 3
                    signals.append(f"RSI {rsi} — oversold, possible reversal")

            if price.get("above_ma20"):
                signals.append("Trading above 20-day MA")
        else:
            if price.get("error") or not price.get("current_price"):
                warnings.append("Could not fetch price data")

        sig.bull_score = round(min(score, 100), 1)
        sig.signals = signals
        sig.warnings = warnings


def group_by_sector(signals: list[TickerSignal]) -> dict[str, list[TickerSignal]]:
    """Group a list of TickerSignals by sector, sorted by avg bull score."""
    groups: dict[str, list[TickerSignal]] = defaultdict(list)
    for sig in signals:
        groups[sig.sector or "Unknown"].append(sig)
    # Sort tickers within each sector by bull score
    for sector in groups:
        groups[sector].sort(key=lambda s: s.bull_score, reverse=True)
    # Sort sectors by their highest bull score
    return dict(sorted(groups.items(), key=lambda kv: kv[1][0].bull_score, reverse=True))
