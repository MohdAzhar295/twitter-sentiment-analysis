from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


# --- PART: Post -- one social post from any source ---
@dataclass
class Post:
    id: str
    text: str
    author: str
    source: str
    likes: int = 0
    replies: int = 0
    created_at: datetime | None = None
    url: str | None = None


# --- PART: FetchResult -- outcome of a fetch operation ---
@dataclass
class FetchResult:
    posts: list[Post]
    source: str
    credible: bool
    message: str
    sources_used: list[str] = field(default_factory=list)
