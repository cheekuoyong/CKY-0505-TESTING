from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from trackers.base_tracker import Post


class InsightEngine:
    """Analyzes a combined list of Posts and surfaces actionable insights."""

    def __init__(self, posts: list[Post]):
        self.posts = posts

    # ------------------------------------------------------------------ #
    #  Platform breakdown                                                  #
    # ------------------------------------------------------------------ #
    def platform_summary(self) -> dict:
        summary = defaultdict(lambda: {
            "post_count": 0, "total_likes": 0,
            "total_comments": 0, "total_shares": 0,
            "total_views": 0, "accounts": set(),
        })
        for p in self.posts:
            s = summary[p.platform]
            s["post_count"] += 1
            s["total_likes"] += p.likes
            s["total_comments"] += p.comments
            s["total_shares"] += p.shares
            s["total_views"] += p.views
            s["accounts"].add(p.account)
        for plat, s in summary.items():
            s["accounts"] = list(s["accounts"])
            n = s["post_count"] or 1
            s["avg_likes"] = round(s["total_likes"] / n, 1)
            s["avg_comments"] = round(s["total_comments"] / n, 1)
            s["avg_engagement"] = round(
                (s["total_likes"] + s["total_comments"] + s["total_shares"]) / n, 1
            )
        return dict(summary)

    # ------------------------------------------------------------------ #
    #  Per-account breakdown                                               #
    # ------------------------------------------------------------------ #
    def account_summary(self) -> dict:
        accounts = defaultdict(lambda: {
            "platform": "", "post_count": 0, "total_likes": 0,
            "total_comments": 0, "total_shares": 0, "total_views": 0,
            "top_post": None, "posting_days": [],
        })
        for p in self.posts:
            a = accounts[f"{p.platform}:{p.account}"]
            a["platform"] = p.platform
            a["post_count"] += 1
            a["total_likes"] += p.likes
            a["total_comments"] += p.comments
            a["total_shares"] += p.shares
            a["total_views"] += p.views
            a["posting_days"].append(p.created_at.strftime("%A"))
            if a["top_post"] is None or p.engagement > a["top_post"].engagement:
                a["top_post"] = p

        for key, a in accounts.items():
            n = a["post_count"] or 1
            a["avg_likes"] = round(a["total_likes"] / n, 1)
            a["avg_comments"] = round(a["total_comments"] / n, 1)
            a["avg_engagement"] = round(
                (a["total_likes"] + a["total_comments"] + a["total_shares"]) / n, 1
            )
            day_counts = Counter(a["posting_days"])
            a["most_active_day"] = day_counts.most_common(1)[0][0] if day_counts else "N/A"
            if a["top_post"]:
                tp = a["top_post"]
                a["top_post"] = {
                    "text": tp.text[:120] + "..." if len(tp.text) > 120 else tp.text,
                    "engagement": tp.engagement,
                    "url": tp.url,
                }
        return dict(accounts)

    # ------------------------------------------------------------------ #
    #  Top hashtags                                                        #
    # ------------------------------------------------------------------ #
    def top_hashtags(self, n: int = 20) -> list[tuple[str, int]]:
        counter = Counter()
        for p in self.posts:
            counter.update(p.hashtags)
        return counter.most_common(n)

    # ------------------------------------------------------------------ #
    #  Trending topics (simple n-gram keyword extraction)                  #
    # ------------------------------------------------------------------ #
    def trending_keywords(self, n: int = 20) -> list[tuple[str, int]]:
        import re
        stop_words = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at",
            "to", "for", "of", "with", "is", "it", "this", "that",
            "i", "you", "we", "he", "she", "they", "my", "your",
            "are", "was", "were", "be", "been", "have", "has", "had",
            "do", "does", "did", "will", "would", "can", "could",
            "not", "no", "so", "as", "from", "by", "rt", "https",
            "http", "co", "amp", "via",
        }
        counter = Counter()
        for p in self.posts:
            words = re.findall(r"\b[a-zA-Z]{4,}\b", p.text.lower())
            clean = [w for w in words if w not in stop_words and not w.startswith("http")]
            counter.update(clean)
        return counter.most_common(n)

    # ------------------------------------------------------------------ #
    #  Sentiment analysis                                                  #
    # ------------------------------------------------------------------ #
    def sentiment_breakdown(self) -> dict:
        try:
            from textblob import TextBlob
        except ImportError:
            return {"error": "Run: pip install textblob && python -m textblob.download_corpora"}

        results = {"positive": 0, "neutral": 0, "negative": 0, "by_platform": {}}
        platform_scores = defaultdict(list)

        for p in self.posts:
            if not p.text.strip():
                continue
            polarity = TextBlob(p.text).sentiment.polarity
            platform_scores[p.platform].append(polarity)
            if polarity > 0.05:
                results["positive"] += 1
            elif polarity < -0.05:
                results["negative"] += 1
            else:
                results["neutral"] += 1

        for plat, scores in platform_scores.items():
            if scores:
                avg = sum(scores) / len(scores)
                results["by_platform"][plat] = {
                    "avg_polarity": round(avg, 3),
                    "tone": "positive" if avg > 0.05 else "negative" if avg < -0.05 else "neutral",
                }
        return results

    # ------------------------------------------------------------------ #
    #  Posting frequency heatmap data                                      #
    # ------------------------------------------------------------------ #
    def posting_heatmap(self) -> dict:
        """Returns post counts by day-of-week and hour."""
        days = defaultdict(int)
        hours = defaultdict(int)
        for p in self.posts:
            days[p.created_at.strftime("%A")] += 1
            hours[p.created_at.hour] += 1
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        return {
            "by_day": {d: days.get(d, 0) for d in day_order},
            "by_hour": {str(h): hours.get(h, 0) for h in range(24)},
            "best_day": max(days, key=days.get) if days else "N/A",
            "best_hour": max(hours, key=hours.get) if hours else "N/A",
        }

    # ------------------------------------------------------------------ #
    #  Cross-platform topic overlap                                        #
    # ------------------------------------------------------------------ #
    def cross_platform_themes(self) -> dict:
        """Find hashtags and keywords appearing on multiple platforms."""
        platform_tags = defaultdict(set)
        for p in self.posts:
            for tag in p.hashtags:
                platform_tags[tag.lower()].add(p.platform)
        shared = {
            tag: list(plats)
            for tag, plats in platform_tags.items()
            if len(plats) > 1
        }
        return shared

    # ------------------------------------------------------------------ #
    #  Best performing content                                             #
    # ------------------------------------------------------------------ #
    def top_posts(self, n: int = 5) -> list[Post]:
        return sorted(self.posts, key=lambda p: p.engagement, reverse=True)[:n]

    # ------------------------------------------------------------------ #
    #  Full analysis bundle                                                #
    # ------------------------------------------------------------------ #
    def full_report(self) -> dict:
        return {
            "generated_at": datetime.now().isoformat(),
            "total_posts_analyzed": len(self.posts),
            "platform_summary": self.platform_summary(),
            "account_summary": self.account_summary(),
            "top_hashtags": self.top_hashtags(),
            "trending_keywords": self.trending_keywords(),
            "sentiment": self.sentiment_breakdown(),
            "posting_heatmap": self.posting_heatmap(),
            "cross_platform_themes": self.cross_platform_themes(),
            "top_posts": [
                {
                    "platform": p.platform,
                    "account": p.account,
                    "text": p.text[:150] + "..." if len(p.text) > 150 else p.text,
                    "engagement": p.engagement,
                    "likes": p.likes,
                    "comments": p.comments,
                    "shares": p.shares,
                    "url": p.url,
                }
                for p in self.top_posts()
            ],
        }
