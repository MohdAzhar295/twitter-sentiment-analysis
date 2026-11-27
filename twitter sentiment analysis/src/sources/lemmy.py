"""Fetch real public posts from Lemy instances (no key required)."""

from __future__ import annotations

from datetime import datetime, timezone

import requests

from src.models import Post

# --- PART: Lemmy instance URLs and request headers ---
INSTANCES = [
  "https://lemmy.world",
  "https://programming.dev",
]
HEADERS = {"User-Agent": "public-sentiment-analysis/1.0"}


# --- PART: Convert one Lemmy API item into a Post object ---
def _post_from_lemmy(item: dict, source_instance: str, kind: str) -> Post | None:
  if kind == "post":
    post = item.get("post", {})
    text = (post.get("name") or "").strip()
    body = (post.get("body") or "").strip()
    if body:
      text = f"{text}\n{body}" if text else body
  else:
    text = (item.get("comment", {}).get("content") or "").strip()

  if not text or len(text) < 15:
    return None

  if kind == "post":
    post = item["post"]
    counts = item.get("counts", {})
    creator = item.get("creator", {})
    post_id = post.get("id")
    return Post(
      id=f"lemmy_{source_instance}_{post_id}",
      text=text,
      author=creator.get("name", "anonymous"),
      source="lemmy",
      likes=int(counts.get("upvotes", 0)),
      replies=int(counts.get("comments", 0)),
      created_at=datetime.fromisoformat(post["published"].replace("Z", "+00:00"))
      if post.get("published")
      else None,
      url=post.get("url"),
    )

  comment = item["comment"]
  counts = item.get("counts", {})
  creator = item.get("creator", {})
  return Post(
    id=f"lemmy_{source_instance}_{comment.get('id')}",
    text=text,
    author=creator.get("name", "anonymous"),
    source="lemmy",
    likes=int(counts.get("upvotes", 0)),
    replies=int(counts.get("child_count", 0)),
    created_at=datetime.fromisoformat(comment["published"].replace("Z", "+00:00"))
    if comment.get("published")
    else None,
  )


# --- PART: Search multiple instances for posts and comments ---
def fetch_posts(topic: str, count: int) -> list[Post]:
  posts: list[Post] = []
  per_instance = max(10, count // len(INSTANCES))

  for instance in INSTANCES:
    for kind, type_param in (("post", "Posts"), ("comment", "Comments")):
      try:
        response = requests.get(
          f"{instance}/api/v3/search",
          params={"q": topic, "type_": type_param, "limit": per_instance, "sort": "TopAll"},
          headers=HEADERS,
          timeout=8,
        )
        response.raise_for_status()
        key = "posts" if kind == "post" else "comments"
        for item in response.json().get(key, []):
          post = _post_from_lemmy(item, instance.replace("https://", ""), kind)
          if post:
            posts.append(post)
      except requests.RequestException:
        continue

    if len(posts) >= count:
      break

  # --- PART: Deduplicate by text prefix before returning ---
  seen: set[str] = set()
  unique: list[Post] = []
  for post in posts:
    key = post.text[:120]
    if key in seen:
      continue
    seen.add(key)
    unique.append(post)

  return unique[:count]
