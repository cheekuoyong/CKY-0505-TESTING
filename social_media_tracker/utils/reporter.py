import json
from datetime import datetime
from pathlib import Path


class Reporter:
    """Renders analysis results to the terminal (rich) and saves JSON/HTML reports."""

    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ #
    #  Console output                                                      #
    # ------------------------------------------------------------------ #
    def print_report(self, report: dict):
        try:
            from rich.console import Console
            from rich.table import Table
            from rich import box
            from rich.panel import Panel
            from rich.text import Text
        except ImportError:
            print(json.dumps(report, indent=2, default=str))
            return

        console = Console()
        console.print()
        console.print(Panel(
            f"[bold cyan]Social Media Analysis Report[/bold cyan]\n"
            f"Generated: {report['generated_at']}\n"
            f"Total posts analyzed: [bold]{report['total_posts_analyzed']}[/bold]",
            expand=False,
        ))

        # Platform summary
        console.print("\n[bold yellow]Platform Summary[/bold yellow]")
        tbl = Table(box=box.SIMPLE_HEAVY, show_header=True, header_style="bold magenta")
        for col in ["Platform", "Posts", "Avg Likes", "Avg Comments", "Avg Engagement", "Accounts"]:
            tbl.add_column(col)
        for plat, s in report.get("platform_summary", {}).items():
            tbl.add_row(
                plat,
                str(s["post_count"]),
                str(s["avg_likes"]),
                str(s["avg_comments"]),
                str(s["avg_engagement"]),
                ", ".join(s["accounts"]),
            )
        console.print(tbl)

        # Account summary
        console.print("\n[bold yellow]Account Performance[/bold yellow]")
        atbl = Table(box=box.SIMPLE_HEAVY, show_header=True, header_style="bold cyan")
        for col in ["Platform", "Account", "Posts", "Avg Engagement", "Best Day", "Top Post Engagement"]:
            atbl.add_column(col)
        for key, a in report.get("account_summary", {}).items():
            _, account = key.split(":", 1)
            top = a.get("top_post") or {}
            atbl.add_row(
                a["platform"], account, str(a["post_count"]),
                str(a["avg_engagement"]), a["most_active_day"],
                str(top.get("engagement", 0)),
            )
        console.print(atbl)

        # Sentiment
        sentiment = report.get("sentiment", {})
        if "error" not in sentiment:
            console.print("\n[bold yellow]Sentiment Breakdown[/bold yellow]")
            pos = sentiment.get("positive", 0)
            neu = sentiment.get("neutral", 0)
            neg = sentiment.get("negative", 0)
            total = pos + neu + neg or 1
            console.print(
                f"  Positive: [green]{pos}[/green] ({pos/total*100:.0f}%)  "
                f"Neutral: [white]{neu}[/white] ({neu/total*100:.0f}%)  "
                f"Negative: [red]{neg}[/red] ({neg/total*100:.0f}%)"
            )
            for plat, info in sentiment.get("by_platform", {}).items():
                color = "green" if info["tone"] == "positive" else "red" if info["tone"] == "negative" else "white"
                console.print(f"  {plat}: [{color}]{info['tone']}[/{color}] (polarity {info['avg_polarity']})")

        # Posting heatmap
        heatmap = report.get("posting_heatmap", {})
        if heatmap:
            console.print("\n[bold yellow]Posting Activity[/bold yellow]")
            console.print(f"  Best day to post: [bold]{heatmap['best_day']}[/bold]")
            console.print(f"  Most active hour: [bold]{heatmap['best_hour']}:00[/bold]")

        # Top hashtags
        hashtags = report.get("top_hashtags", [])
        if hashtags:
            console.print("\n[bold yellow]Top Hashtags[/bold yellow]")
            tags_str = "  " + "  ".join(f"[cyan]#{t}[/cyan] ({c})" for t, c in hashtags[:10])
            console.print(tags_str)

        # Trending keywords
        keywords = report.get("trending_keywords", [])
        if keywords:
            console.print("\n[bold yellow]Trending Keywords[/bold yellow]")
            kw_str = "  " + "  ".join(f"[green]{w}[/green] ({c})" for w, c in keywords[:12])
            console.print(kw_str)

        # Cross-platform themes
        cross = report.get("cross_platform_themes", {})
        if cross:
            console.print("\n[bold yellow]Cross-Platform Shared Topics[/bold yellow]")
            for tag, plats in list(cross.items())[:8]:
                console.print(f"  #{tag}: {', '.join(plats)}")

        # Top posts
        console.print("\n[bold yellow]Top Performing Posts[/bold yellow]")
        for i, post in enumerate(report.get("top_posts", []), 1):
            console.print(
                f"  [bold]{i}.[/bold] [{post['platform']}] @{post['account']} "
                f"| Engagement: [bold]{post['engagement']}[/bold]"
            )
            console.print(f"     {post['text'][:100]}...")
            if post.get("url"):
                console.print(f"     [dim]{post['url']}[/dim]")

        console.print()

    # ------------------------------------------------------------------ #
    #  File output                                                         #
    # ------------------------------------------------------------------ #
    def save_json(self, report: dict) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.output_dir / f"report_{ts}.json"
        path.write_text(json.dumps(report, indent=2, default=str))
        return str(path)

    def save_html(self, report: dict) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.output_dir / f"report_{ts}.html"
        html = self._build_html(report)
        path.write_text(html, encoding="utf-8")
        return str(path)

    def _build_html(self, report: dict) -> str:
        platform_rows = ""
        for plat, s in report.get("platform_summary", {}).items():
            platform_rows += f"""
            <tr>
                <td>{plat}</td><td>{s['post_count']}</td>
                <td>{s['avg_likes']}</td><td>{s['avg_comments']}</td>
                <td>{s['avg_engagement']}</td>
                <td>{', '.join(s['accounts'])}</td>
            </tr>"""

        top_posts_html = ""
        for i, p in enumerate(report.get("top_posts", []), 1):
            top_posts_html += f"""
            <div class="post-card">
                <span class="badge">{p['platform']}</span>
                <strong>@{p['account']}</strong> &mdash; Engagement: <strong>{p['engagement']}</strong><br>
                <p>{p['text'][:200]}</p>
                {'<a href="' + p['url'] + '" target="_blank">View post</a>' if p.get("url") else ""}
            </div>"""

        hashtags_html = " ".join(
            f'<span class="tag">#{t} ({c})</span>'
            for t, c in report.get("top_hashtags", [])[:15]
        )
        keywords_html = " ".join(
            f'<span class="kw">{w} ({c})</span>'
            for w, c in report.get("trending_keywords", [])[:15]
        )

        sentiment = report.get("sentiment", {})
        sentiment_html = ""
        if "error" not in sentiment:
            pos = sentiment.get("positive", 0)
            neu = sentiment.get("neutral", 0)
            neg = sentiment.get("negative", 0)
            total = pos + neu + neg or 1
            sentiment_html = f"""
            <div class="sentiment-bar">
                <div class="pos" style="width:{pos/total*100:.0f}%">{pos/total*100:.0f}% Positive</div>
                <div class="neu" style="width:{neu/total*100:.0f}%">{neu/total*100:.0f}% Neutral</div>
                <div class="neg" style="width:{neg/total*100:.0f}%">{neg/total*100:.0f}% Negative</div>
            </div>"""

        heatmap = report.get("posting_heatmap", {})
        heatmap_html = f"Best day: <strong>{heatmap.get('best_day', 'N/A')}</strong> &nbsp;|&nbsp; Most active hour: <strong>{heatmap.get('best_hour', 'N/A')}:00</strong>" if heatmap else ""

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Social Media Analysis Report</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #0f1117; color: #e0e0e0; margin: 0; padding: 24px; }}
  h1 {{ color: #7ee8fa; }}
  h2 {{ color: #f0b429; margin-top: 32px; border-bottom: 1px solid #333; padding-bottom: 8px; }}
  table {{ border-collapse: collapse; width: 100%; margin: 12px 0; }}
  th {{ background: #1e2230; color: #a78bfa; padding: 10px; text-align: left; }}
  td {{ padding: 8px 10px; border-bottom: 1px solid #2a2d3a; }}
  tr:hover {{ background: #1a1d2e; }}
  .badge {{ background: #2563eb; color: white; padding: 2px 8px; border-radius: 12px; font-size: 0.8em; }}
  .post-card {{ background: #1a1d2e; border: 1px solid #2a2d3a; border-radius: 8px; padding: 14px; margin: 8px 0; }}
  .post-card a {{ color: #7ee8fa; }}
  .tag {{ background: #164e63; color: #7dd3fc; padding: 4px 10px; border-radius: 16px; margin: 3px; display: inline-block; font-size: 0.85em; }}
  .kw {{ background: #14532d; color: #86efac; padding: 4px 10px; border-radius: 16px; margin: 3px; display: inline-block; font-size: 0.85em; }}
  .sentiment-bar {{ display: flex; height: 32px; border-radius: 6px; overflow: hidden; margin: 12px 0; }}
  .pos {{ background: #16a34a; color: white; display: flex; align-items: center; justify-content: center; font-size: 0.85em; }}
  .neu {{ background: #4b5563; color: white; display: flex; align-items: center; justify-content: center; font-size: 0.85em; }}
  .neg {{ background: #dc2626; color: white; display: flex; align-items: center; justify-content: center; font-size: 0.85em; }}
  .meta {{ color: #6b7280; font-size: 0.9em; }}
</style>
</head>
<body>
<h1>Social Media Analysis Report</h1>
<p class="meta">Generated: {report['generated_at']} &nbsp;|&nbsp; Total posts: {report['total_posts_analyzed']}</p>

<h2>Platform Summary</h2>
<table>
  <tr><th>Platform</th><th>Posts</th><th>Avg Likes</th><th>Avg Comments</th><th>Avg Engagement</th><th>Accounts</th></tr>
  {platform_rows}
</table>

<h2>Sentiment Analysis</h2>
{sentiment_html if sentiment_html else '<p>Install textblob for sentiment analysis.</p>'}

<h2>Posting Activity</h2>
<p>{heatmap_html}</p>

<h2>Top Hashtags</h2>
<p>{hashtags_html if hashtags_html else 'No hashtags found.'}</p>

<h2>Trending Keywords</h2>
<p>{keywords_html if keywords_html else 'No keywords found.'}</p>

<h2>Top Performing Posts</h2>
{top_posts_html if top_posts_html else '<p>No posts found.</p>'}

</body>
</html>"""
