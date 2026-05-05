import os
import re
from datetime import datetime, timezone
from .base_tracker import BaseTracker, Post


class InstagramTracker(BaseTracker):
    """
    Tracker for Instagram using instagrapi (session-based).
    Provide IG_USERNAME + IG_PASSWORD in .env for personal accounts,
    or IG_ACCESS_TOKEN + IG_USER_ID for the official Graph API
    (Graph API only works for your own business/creator accounts).
    """

    def __init__(self, config: dict):
        super().__init__(config)
        self.platform = "Instagram"
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client
        try:
            from instagrapi import Client
        except ImportError:
            raise RuntimeError("Run: pip install instagrapi")

        username = os.getenv("IG_USERNAME") or self.config.get("api_keys", {}).get("instagram", {}).get("username", "")
        password = os.getenv("IG_PASSWORD") or self.config.get("api_keys", {}).get("instagram", {}).get("password", "")

        if not username or not password:
            raise RuntimeError(
                "Instagram credentials not set. Add IG_USERNAME and IG_PASSWORD to .env"
            )

        self._client = Client()
        session_file = "data/ig_session.json"
        try:
            self._client.load_settings(session_file)
            self._client.login(username, password)
        except Exception:
            self._client.login(username, password)
            self._client.dump_settings(session_file)

        return self._client

    def fetch_profile(self, username: str) -> dict:
        cl = self._get_client()
        try:
            info = cl.user_info_by_username(username)
            return {
                "platform": self.platform,
                "username": username,
                "name": info.full_name,
                "bio": info.biography,
                "followers": info.follower_count,
                "following": info.following_count,
                "post_count": info.media_count,
                "is_verified": info.is_verified,
                "is_business": info.is_business,
                "category": getattr(info, "category", ""),
            }
        except Exception as e:
            print(f"[Instagram] Profile fetch failed for @{username}: {e}")
            return {}

    def fetch_posts(self, username: str, limit: int = 20) -> list[Post]:
        cl = self._get_client()
        posts = []
        try:
            user_id = cl.user_id_from_username(username)
            medias = cl.user_medias(user_id, amount=limit)
            for m in medias:
                media_type_map = {1: "image", 2: "video", 8: "carousel"}
                media_type = media_type_map.get(m.media_type, "image")
                if m.media_type == 2 and getattr(m, "product_type", "") == "clips":
                    media_type = "reel"

                caption = m.caption_text or ""
                hashtags = re.findall(r"#(\w+)", caption)
                mentions = re.findall(r"@(\w+)", caption)

                posts.append(Post(
                    platform=self.platform,
                    account=username,
                    post_id=str(m.pk),
                    text=caption,
                    created_at=m.taken_at.replace(tzinfo=timezone.utc)
                    if m.taken_at else datetime.now(timezone.utc),
                    likes=m.like_count or 0,
                    comments=m.comment_count or 0,
                    views=getattr(m, "view_count", 0) or 0,
                    url=f"https://www.instagram.com/p/{m.code}/",
                    media_type=media_type,
                    hashtags=hashtags,
                    mentions=mentions,
                    raw={"product_type": getattr(m, "product_type", "")},
                ))
        except Exception as e:
            print(f"[Instagram] Failed to fetch posts for @{username}: {e}")
        return posts
