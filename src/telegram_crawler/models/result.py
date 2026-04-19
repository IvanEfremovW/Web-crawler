from dataclasses import dataclass, field
from datetime import datetime

from .post import TGPost


@dataclass
class CrawlResult:
    university: str
    city: str
    channels_searched: list[int]
    posts: list[TGPost]
    timestamp: datetime = field(default_factory=datetime.now)

    @property
    def total_posts(self) -> int:
        return len(self.posts)

    def to_dict(self) -> dict:
        return {
            "university": self.university,
            "city": self.city,
            "channels_searched": self.channels_searched,
            "total_posts": self.total_posts,
            "timestamp": self.timestamp.isoformat(),
            "posts": [p.to_dict() for p in self.posts],
        }
