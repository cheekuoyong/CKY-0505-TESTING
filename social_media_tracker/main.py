#!/usr/bin/env python3
"""
Social Media Tracker + Stock Screener
Tracks X, Instagram, and Threads accounts, combines data, and analyzes insights.
With --screen mode, extracts stock tickers from posts and scores them for bull-run potential.

Usage:
    python main.py                        # General analysis
    python main.py --screen               # Stock screening mode
    python main.py --platforms x ig       # Only X and Instagram
    python main.py --accounts @chamath @unusual_whales
    python main.py --schedule             # Recurring schedule
    python main.py --report-only          # Analyze last saved data (no new fetch)
    python main.py --screen --no-prices   # Stock screen without live price data
"""

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, str(Path(__file__).parent))

from trackers import XTracker, InstagramTracker, ThreadsTracker
from analyzer import DataCombiner, InsightEngine, StockScreener
from utils import Reporter, StockReporter, load_config


def parse_args():
    p = argparse.ArgumentParser(description="Social Media Tracker & Analyzer")
    p.add_argument("--config", default="config.yaml", help="Path to config file")
    p.add_argument("--platforms", nargs="+", choices=["x", "ig", "threads"],
                   help="Platforms to fetch (default: all configured)")
    p.add_argument("--accounts", nargs="+", metavar="@USER",
                   help="Override account list for all platforms")
    p.add_argument("--limit", type=int, help="Max posts per account")
    p.add_argument("--schedule", action="store_true", help="Run on recurring schedule")
    p.add_argument("--report-only", action="store_true", help="Skip fetch, analyze cached data")
    p.add_argument("--no-html", action="store_true", help="Skip HTML report generation")
    p.add_argument("--output-dir", default=None, help="Override report output directory")
    p.add_argument("--screen", action="store_true",
                   help="Stock screening mode: extract tickers, score bull-run potential")
    p.add_argument("--no-prices", action="store_true",
                   help="Skip live price fetch in stock screening mode")
    return p.parse_args()


def fetch_all_posts(config: dict, platforms: list[str], override_accounts: list[str],
                    limit: int) -> list:
    all_posts = []
    settings = config.get("settings", {})
    accts = config.get("accounts", {})
    fetch_limit = limit or settings.get("fetch_limit", 20)

    def get_accounts(platform_key):
        if override_accounts:
            return [a.lstrip("@") for a in override_accounts]
        return accts.get(platform_key, [])

    if "x" in platforms:
        x_accounts = get_accounts("x")
        if x_accounts:
            print(f"[X] Fetching {len(x_accounts)} account(s)...")
            try:
                tracker = XTracker(config)
                posts = tracker.fetch_all(x_accounts, limit=fetch_limit)
                print(f"[X] Fetched {len(posts)} posts")
                all_posts.extend(posts)
            except RuntimeError as e:
                print(f"[X] Skipped: {e}")

    if "ig" in platforms:
        ig_accounts = get_accounts("instagram")
        if ig_accounts:
            print(f"[Instagram] Fetching {len(ig_accounts)} account(s)...")
            try:
                tracker = InstagramTracker(config)
                posts = tracker.fetch_all(ig_accounts, limit=fetch_limit)
                print(f"[Instagram] Fetched {len(posts)} posts")
                all_posts.extend(posts)
            except RuntimeError as e:
                print(f"[Instagram] Skipped: {e}")

    if "threads" in platforms:
        th_accounts = get_accounts("threads")
        if th_accounts:
            print(f"[Threads] Fetching {len(th_accounts)} account(s)...")
            try:
                tracker = ThreadsTracker(config)
                posts = tracker.fetch_all(th_accounts, limit=fetch_limit)
                print(f"[Threads] Fetched {len(posts)} posts")
                all_posts.extend(posts)
            except RuntimeError as e:
                print(f"[Threads] Skipped: {e}")

    return all_posts


def run_analysis(config: dict, args):
    settings = config.get("settings", {})
    output_dir = args.output_dir or settings.get("output_dir", "reports")
    platforms = args.platforms or ["x", "ig", "threads"]
    override_accounts = [a.lstrip("@") for a in (args.accounts or [])]

    combiner = DataCombiner(output_dir="data")
    reporter = Reporter(output_dir=output_dir)

    if args.report_only:
        # Load most recent saved file
        data_files = sorted(Path("data").glob("combined_*.json"), reverse=True)
        if not data_files:
            print("No cached data found. Run without --report-only first.")
            sys.exit(1)
        raw = combiner.load(data_files[0].name)
        print(f"Loaded {len(raw)} posts from {data_files[0]}")
        from trackers.base_tracker import Post
        from datetime import datetime, timezone
        posts = []
        for r in raw:
            p = Post(
                platform=r["platform"], account=r["account"],
                post_id=r["post_id"], text=r["text"],
                created_at=datetime.fromisoformat(r["created_at"]),
                likes=r["likes"], comments=r["comments"],
                shares=r["shares"], views=r["views"],
                url=r["url"], media_type=r["media_type"],
                hashtags=r["hashtags"], mentions=r["mentions"],
            )
            posts.append(p)
    else:
        posts = fetch_all_posts(config, platforms, override_accounts, args.limit)
        if not posts:
            print("No posts fetched. Check credentials in .env or config.yaml")
            sys.exit(1)
        if settings.get("save_raw_data", True):
            saved = combiner.save(posts)
            print(f"Raw data saved to: {saved}")

    print(f"\nAnalyzing {len(posts)} posts across platforms...")

    # ── Stock screening mode ──────────────────────────────────────────────────
    if getattr(args, "screen", False):
        sc_config = config.get("stock_screening", {})
        fetch_prices = sc_config.get("fetch_prices", True) and not getattr(args, "no_prices", False)
        price_days = sc_config.get("price_history_days", 30)
        min_bull = sc_config.get("min_bull_score", 0)

        print("Running stock screening...")
        if fetch_prices:
            print("Fetching live price data from Yahoo Finance...")

        screener = StockScreener(posts, fetch_prices=fetch_prices, price_days=price_days)
        signals = screener.screen()

        if min_bull > 0:
            signals = [s for s in signals if s.bull_score >= min_bull]

        if not signals:
            print("No stock tickers found in the fetched posts.")
            return

        stock_reporter = StockReporter(output_dir=output_dir)
        stock_reporter.print_screening(signals, posts=posts)

        json_path = stock_reporter.save_json(signals)
        print(f"\nJSON report: {json_path}")
        if not args.no_html:
            html_path = stock_reporter.save_html(signals, posts=posts)
            print(f"HTML report: {html_path}")
        return

    # ── General analysis mode ─────────────────────────────────────────────────
    engine = InsightEngine(posts)
    report = engine.full_report()

    reporter.print_report(report)

    json_path = reporter.save_json(report)
    print(f"\nJSON report: {json_path}")

    if not args.no_html:
        html_path = reporter.save_html(report)
        print(f"HTML report: {html_path}")


def main():
    args = parse_args()

    try:
        config = load_config(args.config)
    except FileNotFoundError as e:
        print(f"Error: {e}")
        sys.exit(1)

    settings = config.get("settings", {})
    interval = settings.get("schedule_interval_minutes", 0)

    if args.schedule and interval > 0:
        try:
            import schedule
            import time
        except ImportError:
            print("Run: pip install schedule")
            sys.exit(1)

        print(f"Scheduling analysis every {interval} minutes. Press Ctrl+C to stop.")
        run_analysis(config, args)
        schedule.every(interval).minutes.do(run_analysis, config=config, args=args)
        while True:
            schedule.run_pending()
            time.sleep(30)
    else:
        run_analysis(config, args)


if __name__ == "__main__":
    main()
