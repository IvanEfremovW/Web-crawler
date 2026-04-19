from dataclasses import dataclass


@dataclass
class TGPost:
    id: int
    channel_id: int
    date: int  # unix timestamp
    text: str
    views: int
    forwards: int
    url: str
    matched_query: str
    channel_username: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "channel_id": self.channel_id,
            "channel_username": self.channel_username,
            "date": self.date,
            "text": self.text,
            "views": self.views,
            "forwards": self.forwards,
            "url": self.url,
            "matched_query": self.matched_query,
        }
