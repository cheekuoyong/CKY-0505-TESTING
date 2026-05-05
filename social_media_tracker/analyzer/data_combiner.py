import json
import os
from datetime import datetime, timezone
from pathlib import Path
from trackers.base_tracker import Post


class DataCombiner:
    """Merges posts from all platforms into a unified dataset."""

    def __init__(self, output_dir: str = "data"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def combine(self, *post_lists: list[Post]) -> list[Post]:
        all_posts = []
        for posts in post_lists:
            all_posts.extend(posts)
        all_posts.sort(key=lambda p: p.created_at, reverse=True)
        return all_posts

    def save(self, posts: list[Post], filename: str = None) -> str:
        if filename is None:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"combined_{ts}.json"
        path = self.output_dir / filename
        records = []
        for p in posts:
            records.append({
                "platform": p.platform,
                "account": p.account,
                "post_id": p.post_id,
                "text": p.text,
                "created_at": p.created_at.isoformat(),
                "likes": p.likes,
                "comments": p.comments,
                "shares": p.shares,
                "views": p.views,
                "engagement": p.engagement,
                "engagement_rate": p.engagement_rate,
                "url": p.url,
                "media_type": p.media_type,
                "hashtags": p.hashtags,
                "mentions": p.mentions,
            })
        path.write_text(json.dumps(records, indent=2, ensure_ascii=False))
        return str(path)

    def load(self, filename: str) -> list[dict]:
        path = self.output_dir / filename
        if not path.exists():
            return []
        return json.loads(path.read_text())
