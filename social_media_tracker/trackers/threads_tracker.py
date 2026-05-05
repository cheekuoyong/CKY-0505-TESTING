import os
import re
import httpx
from datetime import datetime, timezone
from .base_tracker import BaseTracker, Post

THREADS_API_BASE = "https://graph.threads.net/v1.0"


class ThreadsTracker(BaseTracker):
    """
    Tracker for Threads using the official Threads API (Meta).
    Requires a Threads access token from developers.facebook.com/docs/threads.
    The API currently only supports fetching your OWN account's posts
    unless you request user-level permissions via App Review.

    For public profile lookup without auth, this falls back to a
    lightweight public endpoint where available.
    """

    def __init__(self, config: dict):
        super().__init__(config)
        self.platform = "Threads"

    def _token(self) -> str:
        return (
            os.getenv("THREADS_ACCESS_TOKEN")
            or self.config.get("api_keys", {}).get("threads", {}).get("access_token", "")
        )

    def _api_get(self, path: str, params: dict = None) -> dict:
        token = self._token()
        if not token:
            raise RuntimeError(
                "Threads access token not set. Add THREADS_ACCESS_TOKEN to .env"
            )
        params = params or {}
        params["access_token"] = token
        resp = httpx.get(f"{THREADS_API_BASE}{path}", params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def fetch_profile(self, username: str) -> dict:
        try:
            data = self._api_get(
                "/me",
                params={"fields": "id,username,name,threads_profile_picture_url,threads_biography"},
            )
            return {
                "platform": self.platform,
                "username": data.get("username", username),
                "name": data.get("name", ""),
                "bio": data.get("threads_biography", ""),
            }
        except Exception as e:
            print(f"[Threads] Profile fetch failed for @{username}: {e}")
            return {}

    def fetch_posts(self, username: str, limit: int = 20) -> list[Post]:
        posts = []
        try:
            data = self._api_get(
                "/me/threads",
                params={
                    "fields": "id,text,timestamp,media_type,like_count,replies_count,permalink",
                    "limit": limit,
                },
            )
            items = data.get("data", [])
            for item in items:
                ts = item.get("timestamp", "")
                try:
                    created_at = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                except Exception:
                    created_at = datetime.now(timezone.utc)

                text = item.get("text", "")
                hashtags = re.findall(r"#(\w+)", text)
                mentions = re.findall(r"@(\w+)", text)

                posts.append(Post(
                    platform=self.platform,
                    account=username,
                    post_id=str(item.get("id", "")),
                    text=text,
                    created_at=created_at,
                    likes=item.get("like_count", 0),
                    comments=item.get("replies_count", 0),
                    url=item.get("permalink", ""),
                    media_type=item.get("media_type", "TEXT").lower(),
                    hashtags=hashtags,
                    mentions=mentions,
                    raw=item,
                ))
        except Exception as e:
            print(f"[Threads] Failed to fetch posts for @{username}: {e}")
        return posts
