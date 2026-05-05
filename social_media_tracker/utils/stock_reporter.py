"""
Stock-focused terminal and HTML reporter.
Shows: accounts tracked → posts collected → tickers found →
       company + sector → bull score → grouped by sector.
"""
import json
from datetime import datetime
from pathlib import Path

from analyzer.stock_screener import TickerSignal, group_by_sector
from utils.company_meta import get_sector_color
from trackers.base_tracker import Post


SCORE_COLOR = {
    (75, 101): ("bright_green", "STRONG BUY"),
    (55, 75):  ("green",        "BULLISH"),
    (35, 55):  ("yellow",       "WATCH"),
    (0,  35):  ("red",          "WEAK"),
}


def _score_label(score: float) -> tuple[str, str]:
    for (lo, hi), val in SCORE_COLOR.items():
        if lo <= score < hi:
            return val
    return ("bright_green", "STRONG BUY")


class StockReporter:
    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ #
    #  Terminal output                                                     #
    # ------------------------------------------------------------------ #
    def print_screening(self, signals: list[TickerSignal], posts: list[Post] = None):
        try:
            from rich.console import Console
            from rich.table import Table
            from rich import box
            from rich.panel import Panel
            from rich.rule import Rule
        except ImportError:
            for s in signals:
                print(f"{s.ticker} | {s.company_name} | {s.sector} | Score:{s.bull_score}")
            return

        console = Console()
        console.print()

        # ── Header ────────────────────────────────────────────────────────────
        total_posts = len(posts) if posts else sum(s.mention_count for s in signals)
        platforms = sorted({p.platform for p in posts}) if posts else []
        accounts = sorted({p.account for p in posts}) if posts else []

        console.print(Panel(
            f"[bold cyan]Stock Screening Report[/bold cyan]\n"
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
            f"Posts analysed: [bold]{total_posts}[/bold]"
            + (f"  |  Platforms: [bold]{', '.join(platforms)}[/bold]" if platforms else "")
            + (f"\nTracked accounts: [dim]{', '.join('@' + a for a in accounts[:12])}"
               f"{'...' if len(accounts) > 12 else ''}[/dim]" if accounts else ""),
            expand=False,
        ))

        # ── Sector summary ────────────────────────────────────────────────────
        sector_groups = group_by_sector(signals)
        sector_buzz = {
            sector: sum(s.mention_count for s in sigs)
            for sector, sigs in sector_groups.items()
        }

        console.print("\n[bold yellow]Sector Buzz Overview[/bold yellow]")
        sec_tbl = Table(box=box.SIMPLE_HEAVY, show_header=True,
                        header_style="bold magenta", show_lines=False)
        sec_tbl.add_column("Sector", min_width=22)
        sec_tbl.add_column("Tickers Found", justify="right", width=13)
        sec_tbl.add_column("Total Mentions", justify="right", width=14)
        sec_tbl.add_column("Top Ticker", width=12)
        sec_tbl.add_column("Best Bull Score", justify="right", width=14)

        for sector, sigs in sector_groups.items():
            top = sigs[0]
            color, _ = _score_label(top.bull_score)
            sec_tbl.add_row(
                f"[bold]{sector}[/bold]",
                str(len(sigs)),
                str(sector_buzz[sector]),
                f"[bold]{top.ticker}[/bold]",
                f"[{color}]{top.bull_score}[/{color}]",
            )
        console.print(sec_tbl)

        # ── Full ticker table ─────────────────────────────────────────────────
        console.print("\n[bold yellow]All Tickers — Sorted by Bull Score[/bold yellow]")
        tbl = Table(box=box.SIMPLE_HEAVY, show_header=True,
                    header_style="bold cyan", show_lines=False)
        tbl.add_column("#",           style="dim",   width=4)
        tbl.add_column("Ticker",      style="bold",  width=10)
        tbl.add_column("Company",                    width=24)
        tbl.add_column("Sector",                     width=20)
        tbl.add_column("Score",       justify="center", width=7)
        tbl.add_column("Signal",                     width=12)
        tbl.add_column("Mentions",    justify="right", width=9)
        tbl.add_column("Platforms",                  width=22)
        tbl.add_column("Sentiment",                  width=10)
        tbl.add_column("Price",       justify="right", width=9)
        tbl.add_column("1W %",        justify="right", width=7)
        tbl.add_column("RSI",         justify="right", width=5)
        tbl.add_column("Mentioned By",               min_width=20)

        sent_colors = {"bullish": "green", "bearish": "red", "neutral": "white"}

        for rank, sig in enumerate(signals, 1):
            color, label = _score_label(sig.bull_score)
            p = sig.price
            price_str = f"${p['current_price']:.2f}" if p.get("current_price") else "—"
            w1 = p.get("change_1w_pct", 0)
            w1_str = f"{w1:+.1f}%" if p.get("current_price") else "—"
            w1_col = "green" if w1 > 0 else "red"
            rsi_str = str(p.get("rsi_14", "—")) if p.get("rsi_14") is not None else "—"
            sent_col = sent_colors.get(sig.sentiment_label, "white")

            # "Mentioned by" — compact: @acc (Platform)
            by_parts = []
            for plat, accts in sig.mentioned_by.items():
                for acc in accts:
                    by_parts.append(f"@{acc} [{plat[0]}]")
            by_str = ", ".join(by_parts[:4]) + ("…" if len(by_parts) > 4 else "")

            tbl.add_row(
                str(rank),
                sig.ticker,
                sig.company_name[:23] if sig.company_name else "—",
                sig.sector[:19] if sig.sector else "—",
                f"[{color}]{sig.bull_score}[/{color}]",
                f"[{color}]{label}[/{color}]",
                str(sig.mention_count),
                ", ".join(sorted(sig.platforms)),
                f"[{sent_col}]{sig.sentiment_label}[/{sent_col}]",
                price_str,
                f"[{w1_col}]{w1_str}[/{w1_col}]",
                rsi_str,
                f"[dim]{by_str}[/dim]",
            )
        console.print(tbl)

        # ── Top 5 detail cards ────────────────────────────────────────────────
        console.print("\n[bold yellow]Top Candidates — Detail[/bold yellow]")
        for sig in signals[:5]:
            color, label = _score_label(sig.bull_score)
            header = (
                f"[bold]{sig.ticker}[/bold]  "
                f"[dim]{sig.company_name}[/dim]  "
                f"[bold]{sig.sector}[/bold] › {sig.industry}  "
                f"[{color}]● {label} ({sig.bull_score}/100)[/{color}]"
            )
            lines = []
            # Mentioned by
            for plat, accts in sig.mentioned_by.items():
                lines.append(f"  [{plat}] " + ", ".join(f"@{a}" for a in accts))
            lines.append("")
            if sig.signals:
                for s in sig.signals:
                    lines.append(f"  [green]✔[/green] {s}")
            if sig.warnings:
                for w in sig.warnings:
                    lines.append(f"  [red]⚠[/red]  {w}")
            # Best post
            if sig.posts:
                best = max(sig.posts, key=lambda p: p.engagement)
                lines.append(f"\n  [dim]Top post [@{best.account} on {best.platform}] "
                              f"— engagement: {best.engagement:,}[/dim]")
                text_preview = best.text[:140].replace("\n", " ")
                lines.append(f"  [dim]{text_preview}{'…' if len(best.text) > 140 else ''}[/dim]")
                if best.url:
                    lines.append(f"  [dim]{best.url}[/dim]")
            console.print(Panel("\n".join(lines), title=header, expand=False))

        console.print()

    # ------------------------------------------------------------------ #
    #  JSON                                                                #
    # ------------------------------------------------------------------ #
    def save_json(self, signals: list[TickerSignal]) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.output_dir / f"stock_screen_{ts}.json"
        records = []
        for s in signals:
            records.append({
                "ticker": s.ticker,
                "company_name": s.company_name,
                "sector": s.sector,
                "industry": s.industry,
                "bull_score": s.bull_score,
                "signal": _score_label(s.bull_score)[1],
                "mention_count": s.mention_count,
                "platforms": sorted(s.platforms),
                "mentioned_by": s.mentioned_by,
                "sentiment": s.sentiment_label,
                "sentiment_score": s.sentiment_score,
                "avg_engagement": round(s.avg_engagement, 1),
                "signals": s.signals,
                "warnings": s.warnings,
                "price": {k: v for k, v in s.price.items() if k != "recent_candles"},
            })
        path.write_text(json.dumps(records, indent=2, default=str))
        return str(path)

    # ------------------------------------------------------------------ #
    #  HTML                                                                #
    # ------------------------------------------------------------------ #
    def save_html(self, signals: list[TickerSignal], posts: list[Post] = None) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.output_dir / f"stock_screen_{ts}.html"
        path.write_text(self._build_html(signals, posts), encoding="utf-8")
        return str(path)

    def _build_html(self, signals: list[TickerSignal], posts: list[Post] = None) -> str:
        total_posts = len(posts) if posts else sum(s.mention_count for s in signals)
        platforms = sorted({p.platform for p in posts}) if posts else []
        accounts = sorted({p.account for p in posts}) if posts else []

        # Sector overview cards
        sector_groups = group_by_sector(signals)
        sector_cards = ""
        for sector, sigs in sector_groups.items():
            color = get_sector_color(sector)
            tickers_html = " ".join(
                f'<span class="ticker-chip" style="border-color:{color}">'
                f'{s.ticker} <small>{s.bull_score}</small></span>'
                for s in sigs
            )
            sector_cards += f"""
            <div class="sector-card" style="border-top:3px solid {color}">
                <div class="sector-name" style="color:{color}">{sector}</div>
                <div class="sector-stats">
                    {len(sigs)} ticker{'s' if len(sigs)>1 else ''}
                    &nbsp;·&nbsp; {sum(s.mention_count for s in sigs)} mentions
                </div>
                <div class="sector-tickers">{tickers_html}</div>
            </div>"""

        # Main table rows
        rows = ""
        for rank, sig in enumerate(signals, 1):
            p = sig.price
            sc = _score_label(sig.bull_score)
            cls = {"STRONG BUY":"strong","BULLISH":"bullish","WATCH":"watch","WEAK":"weak"}.get(sc[1],"watch")
            price_str = f"${p['current_price']:.2f}" if p.get("current_price") else "—"
            w1 = p.get("change_1w_pct", 0)
            w1_str = f"{w1:+.1f}%" if p.get("current_price") else "—"
            w1_cls = "up" if w1 > 0 else "down"
            rsi = p.get("rsi_14")
            rsi_str = str(rsi) if rsi is not None else "—"
            sec_color = get_sector_color(sig.sector)

            by_parts = []
            for plat, accts in sig.mentioned_by.items():
                for acc in accts:
                    by_parts.append(f"@{acc}")
            by_str = ", ".join(by_parts[:5]) + ("…" if len(by_parts) > 5 else "")

            sent_cls = {"bullish":"up","bearish":"down","neutral":""}.get(sig.sentiment_label,"")
            rows += f"""
            <tr>
                <td class="dim">{rank}</td>
                <td class="ticker-cell">{sig.ticker}</td>
                <td>{sig.company_name}</td>
                <td><span class="sector-tag" style="background:{sec_color}22;color:{sec_color};border:1px solid {sec_color}55">{sig.sector}</span></td>
                <td>{sig.industry}</td>
                <td><span class="badge {cls}">{sig.bull_score}</span></td>
                <td class="{cls}">{sc[1]}</td>
                <td>{sig.mention_count}</td>
                <td>{', '.join(sorted(sig.platforms))}</td>
                <td class="{sent_cls}">{sig.sentiment_label}</td>
                <td>{price_str}</td>
                <td class="{w1_cls}">{w1_str}</td>
                <td>{rsi_str}</td>
                <td class="dim by-cell">{by_str}</td>
            </tr>"""

        # Detail cards for top 8
        cards = ""
        for sig in signals[:8]:
            sc = _score_label(sig.bull_score)
            cls = {"STRONG BUY":"strong","BULLISH":"bullish","WATCH":"watch","WEAK":"weak"}.get(sc[1],"watch")
            sec_color = get_sector_color(sig.sector)
            p = sig.price

            price_block = ""
            if p.get("current_price"):
                w1c = "up" if p.get("change_1w_pct", 0) > 0 else "down"
                m1c = "up" if p.get("change_1m_pct", 0) > 0 else "down"
                mc = p.get("market_cap")
                mc_str = f"${mc/1e9:.1f}B" if mc and mc >= 1e9 else (f"${mc/1e6:.0f}M" if mc else "—")
                price_block = f"""
                <div class="price-row">
                    <span>Price: <strong>${p['current_price']:.2f}</strong></span>
                    <span class="{w1c}">1W: {p.get('change_1w_pct',0):+.1f}%</span>
                    <span class="{m1c}">1M: {p.get('change_1m_pct',0):+.1f}%</span>
                    <span>Vol: {p.get('volume_ratio',0):.1f}x avg</span>
                    <span>RSI: {p.get('rsi_14','—')}</span>
                    <span>Mkt Cap: {mc_str}</span>
                </div>"""

            by_html = "".join(
                f'<span class="acct-tag">@{acc} <span class="plat">{plat}</span></span>'
                for plat, accts in sig.mentioned_by.items()
                for acc in accts
            )
            sig_items = "".join(f"<li class='ok'>✔ {s}</li>" for s in sig.signals)
            warn_items = "".join(f"<li class='warn'>⚠ {w}</li>" for w in sig.warnings)
            best = max(sig.posts, key=lambda pp: pp.engagement) if sig.posts else None
            post_html = ""
            if best:
                post_html = f"""
                <div class="post-snip">
                    <span class="plat-badge">{best.platform}</span>
                    <span class="acc">@{best.account}</span> &nbsp;·&nbsp; Engagement: <strong>{best.engagement:,}</strong><br>
                    <p>{best.text[:220]}</p>
                    {'<a href="' + best.url + '" target="_blank">View post →</a>' if best.url else ""}
                </div>"""

            cards += f"""
            <div class="card {cls}" style="border-left-color:{sec_color if cls=='watch' else ''}">
                <div class="card-header">
                    <span class="card-ticker">{sig.ticker}</span>
                    <span class="badge {cls}">{sig.bull_score}/100</span>
                    <span class="{cls}">{sc[1]}</span>
                    <span class="sector-tag" style="background:{sec_color}22;color:{sec_color};border:1px solid {sec_color}55">{sig.sector}</span>
                </div>
                <div class="company-name">{sig.company_name} &nbsp;<span class="dim">{sig.industry}</span></div>
                <div class="mentioned-by">Mentioned by: {by_html}</div>
                {price_block}
                <ul class="sig-list">{sig_items}{warn_items}</ul>
                {post_html}
            </div>"""

        tracked_html = (
            "<div class='tracked-row'>"
            + "".join(f'<span class="acct-tag">@{a}</span>' for a in accounts[:20])
            + ("…" if len(accounts) > 20 else "")
            + f" &nbsp;|&nbsp; Platforms: <strong>{', '.join(platforms)}</strong>"
            + f" &nbsp;|&nbsp; Posts collected: <strong>{total_posts}</strong>"
            + "</div>"
        ) if accounts else ""

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>Stock Screening — Social Buzz</title>
<style>
  *{{ box-sizing:border-box; margin:0; padding:0; }}
  body{{ font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
        background:#0d1117;color:#c9d1d9;padding:24px; }}
  h1{{ color:#58a6ff;font-size:1.6em;margin-bottom:4px; }}
  h2{{ color:#e6b450;border-bottom:1px solid #21262d;padding-bottom:6px;
       margin:28px 0 12px; }}
  .meta{{ color:#6e7681;font-size:0.88em;margin-bottom:20px; }}
  .tracked-row{{ background:#161b22;border:1px solid #30363d;border-radius:8px;
                padding:10px 14px;margin-bottom:20px;font-size:0.88em; }}

  /* Sector grid */
  .sector-grid{{ display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px;margin-bottom:8px; }}
  .sector-card{{ background:#161b22;border:1px solid #30363d;border-radius:8px;padding:14px; }}
  .sector-name{{ font-weight:bold;font-size:1em;margin-bottom:4px; }}
  .sector-stats{{ color:#6e7681;font-size:0.82em;margin-bottom:8px; }}
  .sector-tickers{{ display:flex;flex-wrap:wrap;gap:6px; }}
  .ticker-chip{{ background:#0d1117;border:1px solid;border-radius:14px;
                padding:2px 9px;font-size:0.82em;font-weight:bold; }}
  .ticker-chip small{{ color:#8b949e;font-weight:normal; }}

  /* Table */
  table{{ border-collapse:collapse;width:100%;font-size:0.85em;margin-top:8px; }}
  th{{ background:#161b22;color:#8b949e;padding:8px 10px;text-align:left;position:sticky;top:0; }}
  td{{ padding:7px 10px;border-bottom:1px solid #21262d;white-space:nowrap; }}
  tr:hover{{ background:#161b22; }}
  .ticker-cell{{ font-weight:bold;font-size:1.05em;letter-spacing:.04em; }}
  .dim{{ color:#6e7681; }}
  .by-cell{{ max-width:160px;overflow:hidden;text-overflow:ellipsis; }}

  /* Score badges */
  .badge{{ padding:2px 9px;border-radius:10px;font-weight:bold; }}
  .strong{{ color:#3fb950; }} .strong.badge{{ background:#0f3d1a; }}
  .bullish{{ color:#79c0ff; }} .bullish.badge{{ background:#0c2d6b; }}
  .watch{{ color:#e6b450; }}  .watch.badge{{ background:#3d2e00; }}
  .weak{{ color:#f85149; }}   .weak.badge{{ background:#3d0000; }}
  .up{{ color:#3fb950; }} .down{{ color:#f85149; }}

  .sector-tag{{ padding:2px 8px;border-radius:10px;font-size:0.8em;white-space:nowrap; }}

  /* Detail cards */
  .card{{ background:#161b22;border:1px solid #30363d;border-radius:10px;
          padding:16px;margin:12px 0;border-left:4px solid #30363d; }}
  .card.strong{{ border-left-color:#3fb950; }}
  .card.bullish{{ border-left-color:#79c0ff; }}
  .card.weak{{ border-left-color:#f85149; }}
  .card-header{{ display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:6px; }}
  .card-ticker{{ font-size:1.5em;font-weight:bold; }}
  .company-name{{ color:#8b949e;font-size:0.9em;margin-bottom:8px; }}
  .mentioned-by{{ font-size:0.85em;margin-bottom:8px; }}
  .acct-tag{{ background:#21262d;padding:2px 8px;border-radius:10px;
              margin:2px;display:inline-block;font-size:0.85em; }}
  .acct-tag .plat{{ color:#6e7681;font-size:0.8em; }}
  .plat-badge{{ background:#21262d;padding:2px 7px;border-radius:10px;font-size:0.8em; }}
  .acc{{ color:#58a6ff; }}
  .price-row{{ display:flex;gap:16px;font-size:0.88em;
               background:#0d1117;padding:8px 12px;border-radius:6px;margin:8px 0;flex-wrap:wrap; }}
  .sig-list{{ list-style:none;padding:4px 0;font-size:0.88em; }}
  .sig-list li{{ margin:2px 0; }}
  .ok{{ color:#3fb950; }} .warn{{ color:#e6b450; }}
  .post-snip{{ background:#0d1117;border-radius:6px;padding:10px;
               margin-top:10px;font-size:0.87em; }}
  .post-snip a{{ color:#58a6ff; }}
  .post-snip p{{ color:#8b949e;margin:4px 0; }}

  footer{{ color:#4b5563;font-size:0.82em;margin-top:32px;padding-top:12px;
           border-top:1px solid #21262d; }}
</style>
</head>
<body>
<h1>Stock Screening — Social Buzz Dashboard</h1>
<p class="meta">
    {datetime.now().strftime('%Y-%m-%d %H:%M')} &nbsp;·&nbsp;
    {len(signals)} tickers screened across {len(sector_groups)} sectors
</p>
{tracked_html}

<h2>Sector Overview</h2>
<div class="sector-grid">{sector_cards}</div>

<h2>All Tickers — Ranked by Bull Score</h2>
<table>
  <tr>
    <th>#</th><th>Ticker</th><th>Company</th><th>Sector</th><th>Industry</th>
    <th>Score</th><th>Signal</th><th>Mentions</th><th>Platforms</th>
    <th>Sentiment</th><th>Price</th><th>1W %</th><th>RSI</th><th>Mentioned By</th>
  </tr>
  {rows}
</table>

<h2>Top Candidates</h2>
{cards}

<footer>⚠ For informational purposes only. Not financial advice. Always do your own research (DYOR).</footer>
</body>
</html>"""
