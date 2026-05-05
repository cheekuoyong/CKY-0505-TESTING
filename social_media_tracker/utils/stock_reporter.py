"""
Stock-focused terminal and HTML reporter.
Renders the TickerSignal list into a clear screening dashboard.
"""
import json
from datetime import datetime
from pathlib import Path
from analyzer.stock_screener import TickerSignal


SCORE_COLOR = {
    (75, 101): ("bright_green", "STRONG BUY SIGNAL"),
    (55, 75):  ("green",        "BULLISH"),
    (35, 55):  ("yellow",       "WATCH"),
    (0,  35):  ("red",          "WEAK / AVOID"),
}

def _score_label(score: float) -> tuple[str, str]:
    for (lo, hi), (color, label) in SCORE_COLOR.items():
        if lo <= score < hi:
            return color, label
    return "bright_green", "STRONG BUY SIGNAL"


class StockReporter:
    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ #
    #  Terminal                                                            #
    # ------------------------------------------------------------------ #
    def print_screening(self, signals: list[TickerSignal]):
        try:
            from rich.console import Console
            from rich.table import Table
            from rich import box
            from rich.panel import Panel
            from rich.text import Text
        except ImportError:
            for s in signals:
                print(f"{s.ticker}  Bull Score: {s.bull_score}  {s.signals}")
            return

        console = Console()
        console.print()
        console.print(Panel(
            "[bold cyan]Stock Screening — Social Buzz + Market Data[/bold cyan]\n"
            f"Screened [bold]{len(signals)}[/bold] tickers  |  "
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            expand=False,
        ))

        # Main table
        tbl = Table(box=box.SIMPLE_HEAVY, show_header=True, header_style="bold magenta",
                    show_lines=False)
        tbl.add_column("Rank", style="dim", width=4)
        tbl.add_column("Ticker", style="bold", width=10)
        tbl.add_column("Bull Score", justify="center", width=10)
        tbl.add_column("Signal", width=18)
        tbl.add_column("Mentions", justify="right", width=9)
        tbl.add_column("Platforms", width=22)
        tbl.add_column("Sentiment", width=10)
        tbl.add_column("Price", justify="right", width=10)
        tbl.add_column("1W %", justify="right", width=7)
        tbl.add_column("Vol Ratio", justify="right", width=9)
        tbl.add_column("RSI", justify="right", width=6)

        for rank, sig in enumerate(signals, 1):
            color, label = _score_label(sig.bull_score)
            p = sig.price

            price_str = f"${p['current_price']:.2f}" if p.get("current_price") else "N/A"
            w1_str = f"{p.get('change_1w_pct', 0):+.1f}%" if p.get("current_price") else "N/A"
            vol_str = f"{p.get('volume_ratio', 0):.1f}x" if p.get("volume_ratio") else "N/A"
            rsi_str = str(p.get("rsi_14", "N/A")) if p.get("rsi_14") is not None else "N/A"

            # Sentiment color
            sent_colors = {"bullish": "green", "bearish": "red", "neutral": "white"}
            sent_col = sent_colors.get(sig.sentiment_label, "white")

            # 1W color
            w1_val = p.get("change_1w_pct", 0)
            w1_col = "green" if w1_val > 0 else "red"

            tbl.add_row(
                str(rank),
                f"[bold]{sig.ticker}[/bold]",
                f"[{color}]{sig.bull_score}[/{color}]",
                f"[{color}]{label}[/{color}]",
                str(sig.mention_count),
                ", ".join(sorted(sig.platforms)),
                f"[{sent_col}]{sig.sentiment_label}[/{sent_col}]",
                price_str,
                f"[{w1_col}]{w1_str}[/{w1_col}]",
                vol_str,
                rsi_str,
            )

        console.print(tbl)

        # Detail cards for top 5
        console.print("\n[bold yellow]Top Signal Details[/bold yellow]")
        for sig in signals[:5]:
            color, label = _score_label(sig.bull_score)
            header = f"[bold]{sig.ticker}[/bold]  [{color}]● {label} ({sig.bull_score}/100)[/{color}]"
            body_lines = []
            if sig.signals:
                body_lines.append("[green]✔ " + "[/green]  [green]✔ ".join(sig.signals) + "[/green]")
            if sig.warnings:
                body_lines.append("[red]⚠ " + "[/red]  [red]⚠ ".join(sig.warnings) + "[/red]")
            # Top post for this ticker
            if sig.posts:
                best = max(sig.posts, key=lambda p: p.engagement)
                body_lines.append(
                    f"\n[dim]Top post [{best.platform}] @{best.account} "
                    f"| eng: {best.engagement:,}[/dim]"
                )
                body_lines.append(f"[dim]{best.text[:120]}...[/dim]" if len(best.text) > 120 else f"[dim]{best.text}[/dim]")
                if best.url:
                    body_lines.append(f"[dim]{best.url}[/dim]")
            console.print(Panel("\n".join(body_lines), title=header, expand=False))

        console.print()

    # ------------------------------------------------------------------ #
    #  File output                                                         #
    # ------------------------------------------------------------------ #
    def save_json(self, signals: list[TickerSignal]) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.output_dir / f"stock_screen_{ts}.json"
        records = []
        for s in signals:
            records.append({
                "ticker": s.ticker,
                "bull_score": s.bull_score,
                "signal_label": _score_label(s.bull_score)[1],
                "mention_count": s.mention_count,
                "platforms": list(s.platforms),
                "sentiment": s.sentiment_label,
                "sentiment_score": s.sentiment_score,
                "avg_engagement": round(s.avg_engagement, 1),
                "signals": s.signals,
                "warnings": s.warnings,
                "price": s.price,
            })
        path.write_text(json.dumps(records, indent=2, default=str))
        return str(path)

    def save_html(self, signals: list[TickerSignal]) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.output_dir / f"stock_screen_{ts}.html"
        path.write_text(self._build_html(signals), encoding="utf-8")
        return str(path)

    def _build_html(self, signals: list[TickerSignal]) -> str:
        def score_class(score):
            if score >= 75: return "strong"
            if score >= 55: return "bullish"
            if score >= 35: return "watch"
            return "weak"

        rows = ""
        for rank, sig in enumerate(signals, 1):
            p = sig.price
            cls = score_class(sig.bull_score)
            price_str = f"${p['current_price']:.2f}" if p.get("current_price") else "—"
            w1 = p.get("change_1w_pct", 0)
            w1_str = f"{w1:+.1f}%" if p.get("current_price") else "—"
            w1_cls = "up" if w1 > 0 else "down"
            vol_str = f"{p.get('volume_ratio', 0):.1f}x" if p.get("volume_ratio") else "—"
            rsi = p.get("rsi_14")
            rsi_str = str(rsi) if rsi is not None else "—"
            signals_str = " | ".join(sig.signals) if sig.signals else "—"
            warnings_str = " | ".join(sig.warnings) if sig.warnings else ""
            rows += f"""
            <tr>
                <td>{rank}</td>
                <td class="ticker">{sig.ticker}</td>
                <td><span class="badge {cls}">{sig.bull_score}</span></td>
                <td class="{cls}">{_score_label(sig.bull_score)[1]}</td>
                <td>{sig.mention_count}</td>
                <td>{', '.join(sorted(sig.platforms))}</td>
                <td class="{'up' if sig.sentiment_label=='bullish' else 'down' if sig.sentiment_label=='bearish' else ''}">{sig.sentiment_label}</td>
                <td>{price_str}</td>
                <td class="{w1_cls}">{w1_str}</td>
                <td>{vol_str}</td>
                <td>{rsi_str}</td>
                <td class="signals">{signals_str}{"<br><span class='warn'>⚠ " + warnings_str + "</span>" if warnings_str else ""}</td>
            </tr>"""

        cards = ""
        for sig in signals[:8]:
            cls = score_class(sig.bull_score)
            best = max(sig.posts, key=lambda p: p.engagement) if sig.posts else None
            sig_items = "".join(f"<li class='sig-ok'>✔ {s}</li>" for s in sig.signals)
            warn_items = "".join(f"<li class='sig-warn'>⚠ {w}</li>" for w in sig.warnings)
            post_html = ""
            if best:
                post_html = f"""
                <div class="post-snip">
                    <span class="plat-badge">{best.platform}</span>
                    <span class="acct">@{best.account}</span> · Engagement: <strong>{best.engagement:,}</strong><br>
                    <p>{best.text[:200]}</p>
                    {'<a href="' + best.url + '" target="_blank">View post →</a>' if best.url else ""}
                </div>"""
            p = sig.price
            price_block = ""
            if p.get("current_price"):
                w1c = "up" if p.get("change_1w_pct", 0) > 0 else "down"
                m1c = "up" if p.get("change_1m_pct", 0) > 0 else "down"
                price_block = f"""
                <div class="price-row">
                    <span>Price: <strong>${p['current_price']:.2f}</strong></span>
                    <span class="{w1c}">1W: {p.get('change_1w_pct', 0):+.1f}%</span>
                    <span class="{m1c}">1M: {p.get('change_1m_pct', 0):+.1f}%</span>
                    <span>Vol: {p.get('volume_ratio', 0):.1f}x</span>
                    <span>RSI: {p.get('rsi_14', '—')}</span>
                </div>"""
            cards += f"""
            <div class="card {cls}">
                <div class="card-header">
                    <span class="card-ticker">{sig.ticker}</span>
                    <span class="card-score badge {cls}">{sig.bull_score}/100</span>
                    <span class="card-label {cls}">{_score_label(sig.bull_score)[1]}</span>
                </div>
                {price_block}
                <ul>{sig_items}{warn_items}</ul>
                {post_html}
            </div>"""

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Stock Screening — Social Buzz Report</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #0d1117; color: #c9d1d9; margin: 0; padding: 24px; }}
  h1 {{ color: #58a6ff; margin-bottom: 4px; }}
  .meta {{ color: #6e7681; font-size: 0.9em; margin-bottom: 24px; }}
  h2 {{ color: #e6b450; border-bottom: 1px solid #21262d; padding-bottom: 6px; margin-top: 32px; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 0.9em; }}
  th {{ background: #161b22; color: #8b949e; padding: 8px 10px; text-align: left; position: sticky; top: 0; }}
  td {{ padding: 7px 10px; border-bottom: 1px solid #21262d; }}
  tr:hover {{ background: #161b22; }}
  .ticker {{ font-weight: bold; font-size: 1.05em; letter-spacing: 0.05em; }}
  .badge {{ padding: 3px 10px; border-radius: 12px; font-weight: bold; font-size: 0.95em; }}
  .strong {{ color: #3fb950; }}  .strong.badge {{ background: #0f3d1a; }}
  .bullish {{ color: #79c0ff; }}  .bullish.badge {{ background: #0c2d6b; }}
  .watch {{ color: #e6b450; }}   .watch.badge {{ background: #3d2e00; }}
  .weak {{ color: #f85149; }}    .weak.badge {{ background: #3d0000; }}
  .up {{ color: #3fb950; }} .down {{ color: #f85149; }}
  .signals {{ font-size: 0.8em; color: #8b949e; }}
  .warn {{ color: #e6b450; }}
  .plat-badge {{ background: #21262d; padding: 2px 7px; border-radius: 10px; font-size: 0.8em; }}
  .acct {{ color: #58a6ff; }}
  .card {{ background: #161b22; border: 1px solid #30363d; border-radius: 10px; padding: 16px; margin: 12px 0; border-left: 4px solid; }}
  .card.strong {{ border-left-color: #3fb950; }}
  .card.bullish {{ border-left-color: #79c0ff; }}
  .card.watch {{ border-left-color: #e6b450; }}
  .card.weak {{ border-left-color: #f85149; }}
  .card-header {{ display: flex; align-items: center; gap: 12px; margin-bottom: 10px; }}
  .card-ticker {{ font-size: 1.4em; font-weight: bold; }}
  .card-score {{ font-size: 1em; }}
  .card-label {{ font-size: 0.85em; font-weight: bold; }}
  .price-row {{ display: flex; gap: 18px; font-size: 0.9em; margin: 6px 0 10px; background: #0d1117; padding: 8px 12px; border-radius: 6px; }}
  .post-snip {{ background: #0d1117; border-radius: 6px; padding: 10px; margin-top: 10px; font-size: 0.88em; }}
  .post-snip a {{ color: #58a6ff; }}
  .post-snip p {{ margin: 4px 0; color: #8b949e; }}
  ul {{ margin: 4px 0; padding-left: 18px; }}
  li {{ font-size: 0.88em; margin: 2px 0; }}
  .sig-ok {{ color: #3fb950; }}
  .sig-warn {{ color: #e6b450; }}
</style>
</head>
<body>
<h1>Stock Screening Dashboard</h1>
<p class="meta">Social Buzz + Market Data · Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} · {len(signals)} tickers screened</p>

<h2>Screening Results</h2>
<table>
  <tr>
    <th>#</th><th>Ticker</th><th>Bull Score</th><th>Signal</th>
    <th>Mentions</th><th>Platforms</th><th>Sentiment</th>
    <th>Price</th><th>1W %</th><th>Vol Ratio</th><th>RSI</th><th>Key Signals</th>
  </tr>
  {rows}
</table>

<h2>Top Candidates</h2>
{cards}

<p class="meta">⚠ This is for informational purposes only. Not financial advice. Always do your own research (DYOR).</p>
</body>
</html>"""
