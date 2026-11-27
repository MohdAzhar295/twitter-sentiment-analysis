"""Fetch real public posts from Hacker News via the Algolia API (no key required)."""

from __future__ import annotations

from datetime import datetime, timezone

import requests

from src.models import Post

# --- PART: API endpoint and request headers ---
API_URL = "https://hn.algolia.com/api/v1/search"
HEADERS = {"User-Agent": "public-sentiment-analysis/1.0"}


# --- PART: Extract readable text from an Algolia search hit ---
def _extract_text(hit: dict) -> str | None:
  parts: list[str] = []
  for key in ("comment_text", "story_title", "title", "story_text"):
    value = hit.get(key)
    if value and isinstance(value, str):
      parts.append(value.strip())
  if not parts:
    return None
  return " — ".join(dict.fromkeys(parts))


# --- PART: Paginated search loop (fetch posts until count is met) ---
def fetch_posts(topic: str, count: int) -> list[Post]:
  posts: list[Post] = []
  page = 0

  while len(posts) < count:
    response = requests.get(
      API_URL,
      params={
        "query": topic,
        "hitsPerPage": min(100, count - len(posts)),
        "page": page,
      },
      headers=HEADERS,
      timeout=20,
    )
    response.raise_for_status()
    hits = response.json().get("hits", [])
    if not hits:
      break

    for hit in hits:
      text = _extract_text(hit)
      if not text or len(text) < 15:
        continue

      created = hit.get("created_at_i")
      posts.append(
        Post(
          id=f"hn_{hit.get('objectID', len(posts))}",
          text=text,
          author=hit.get("author") or "anonymous",
          source="hackernews",
          likes=int(hit.get("points") or hit.get("comment_points") or 0),
          replies=int(hit.get("num_comments") or 0),
          created_at=datetime.fromtimestamp(created, tz=timezone.utc) if created else None,
          url=hit.get("url") or hit.get("story_url"),
        )
      )
      if len(posts) >= count:
        break

    page += 1
    if page > 5:
      break

  return posts[:count]
