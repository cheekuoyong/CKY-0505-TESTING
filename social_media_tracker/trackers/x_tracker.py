import os
import re
from datetime import datetime, timezone
from .base_tracker import BaseTracker, Post


class XTracker(BaseTracker):
    """
    Tracker for X (Twitter) using the v2 API via tweepy.
    Requires a Bearer Token from developer.twitter.com.
    Free tier: 1 app / 500k tweets read per month.
    """

    def __init__(self, config: dict):
        super().__init__(config)
        self.platform = "X"
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client
        try:
            import tweepy
        except ImportError:
            raise RuntimeError("Run: pip install tweepy")

        bearer = (
            os.getenv("X_BEARER_TOKEN")
            or self.config.get("api_keys", {}).get("x", {}).get("bearer_token", "")
        )
        if not bearer:
            raise RuntimeError(
                "X Bearer Token not set. Add X_BEARER_TOKEN to .env or config.yaml"
            )
        self._client = tweepy.Client(bearer_token=bearer, wait_on_rate_limit=True)
        return self._client

    def fetch_profile(self, username: str) -> dict:
        client = self._get_client()
        import tweepy
        try:
            resp = client.get_user(
                username=username,
                user_fields=["public_metrics", "description", "profile_image_url", "verified"],
            )
            if resp.data is None:
                return {}
            u = resp.data
            return {
                "platform": self.platform,
                "username": username,
                "name": u.name,
                "description": u.description,
                "followers": u.public_metrics.get("followers_count", 0),
                "following": u.public_metrics.get("following_count", 0),
                "tweet_count": u.public_metrics.get("tweet_count", 0),
                "verified": getattr(u, "verified", False),
            }
        except tweepy.TweepyException as e:
            print(f"[X] Profile fetch failed for @{username}: {e}")
            return {}

    def fetch_posts(self, username: str, limit: int = 20) -> list[Post]:
        client = self._get_client()
        import tweepy
        posts = []
        try:
            user_resp = client.get_user(username=username)
            if not user_resp.data:
                return []
            user_id = user_resp.data.id

            tweets = client.get_users_tweets(
                id=user_id,
                max_results=min(limit, 100),
                tweet_fields=[
                    "created_at", "public_metrics", "entities",
                    "attachments", "referenced_tweets",
                ],
                expansions=["attachments.media_keys"],
                media_fields=["type"],
            )
            if not tweets.data:
                return []

            media_map = {}
            if tweets.includes and "media" in tweets.includes:
                for m in tweets.includes["media"]:
                    media_map[m.media_key] = m.type

            for t in tweets.data:
                metrics = t.public_metrics or {}
                entities = t.entities or {}
                hashtags = [h["tag"] for h in entities.get("hashtags", [])]
                mentions = [m["username"] for m in entities.get("mentions", [])]

                media_type = "text"
                if t.attachments and t.attachments.get("media_keys"):
                    key = t.attachments["media_keys"][0]
                    media_type = media_map.get(key, "media")

                posts.append(Post(
                    platform=self.platform,
                    account=username,
                    post_id=str(t.id),
                    text=t.text,
                    created_at=t.created_at.replace(tzinfo=timezone.utc)
                    if t.created_at else datetime.now(timezone.utc),
                    likes=metrics.get("like_count", 0),
                    comments=metrics.get("reply_count", 0),
                    shares=metrics.get("retweet_count", 0),
                    views=metrics.get("impression_count", 0),
                    url=f"https://x.com/{username}/status/{t.id}",
                    media_type=media_type,
                    hashtags=hashtags,
                    mentions=mentions,
                    raw={"metrics": metrics},
                ))
        except tweepy.TweepyException as e:
            print(f"[X] Failed to fetch tweets for @{username}: {e}")
        return posts
