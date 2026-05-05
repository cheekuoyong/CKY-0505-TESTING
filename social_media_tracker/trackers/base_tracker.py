from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Post:
    platform: str
    account: str
    post_id: str
    text: str
    created_at: datetime
    likes: int = 0
    comments: int = 0
    shares: int = 0
    views: int = 0
    url: str = ""
    media_type: str = "text"  # text, image, video, reel
    hashtags: list = field(default_factory=list)
    mentions: list = field(default_factory=list)
    raw: dict = field(default_factory=dict)

    @property
    def engagement(self) -> int:
        return self.likes + self.comments + self.shares

    @property
    def engagement_rate(self) -> float:
        if self.views == 0:
            return 0.0
        return round(self.engagement / self.views * 100, 2)


class BaseTracker(ABC):
    def __init__(self, config: dict):
        self.config = config
        self.platform = ""

    @abstractmethod
    def fetch_posts(self, username: str, limit: int = 20) -> list[Post]:
        """Fetch recent posts for a given account."""
        pass

    @abstractmethod
    def fetch_profile(self, username: str) -> dict:
        """Fetch profile/account metadata."""
        pass

    def fetch_all(self, usernames: list[str], limit: int = 20) -> list[Post]:
        all_posts = []
        for username in usernames:
            try:
                posts = self.fetch_posts(username, limit)
                all_posts.extend(posts)
            except Exception as e:
                print(f"[{self.platform}] Error fetching @{username}: {e}")
        return all_posts
