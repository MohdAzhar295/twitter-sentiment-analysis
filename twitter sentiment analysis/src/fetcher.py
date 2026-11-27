"""Orchestrate fetching real public posts from multiple sources."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError as FuturesTimeout

from src.models import FetchResult, Post
from src.sources import hackernews, lemmy, news, twitter

# --- PART: Human-readable labels for each source option ---
SOURCE_LABELS = {
  "all": "Hacker News + Google News + Lemmy",
  "hackernews": "Hacker News",
  "news": "Google News",
  "lemmy": "Lemmy",
  "twitter": "Twitter/X (latest)",
}


# --- PART: Check which sources are available right now ---
def available_sources() -> dict[str, bool]:
  return {
    "hackernews": True,
    "news": True,
    "lemmy": True,
    "twitter": twitter.has_credentials(),
    "all": True,
  }


# --- PART: Remove duplicate posts by normalized text prefix ---
def _dedupe_posts(posts: list[Post]) -> list[Post]:
  seen: set[str] = set()
  unique: list[Post] = []
  for post in posts:
    key = " ".join(post.text.lower().split())[:160]
    if key in seen:
      continue
    seen.add(key)
    unique.append(post)
  return unique


# --- PART: Safe wrapper so one failing source does not kill the run ---
def _safe_fetch(label: str, fn, topic: str, count: int) -> tuple[str, list[Post]]:
  try:
    return label, fn(topic, count) or []
  except Exception:
    return label, []


# --- PART: Main fetch orchestrator (routes to the right source module) ---
def fetch_posts(topic: str, count: int = 100, source: str = "all") -> FetchResult:
  """Fetch real public posts about a topic. No demo or fabricated data."""
  topic_clean = topic.strip()
  if not topic_clean:
    return FetchResult([], "unavailable", False, "Topic cannot be empty.")

  source = source.lower()
  posts: list[Post] = []
  sources_used: list[str] = []

  try:
    if source == "all":
      # Fetch free sources in parallel for speed and reliability
      per = max(count // 3, 15)
      jobs = [
        ("Hacker News", hackernews.fetch_posts, per),
        ("Google News", news.fetch_posts, per),
        ("Lemmy", lemmy.fetch_posts, max(count - 2 * per, 10)),
      ]
      with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [
          pool.submit(_safe_fetch, label, fn, topic_clean, n)
          for label, fn, n in jobs
        ]
        try:
          for fut in as_completed(futures, timeout=25):
            label, batch = fut.result()
            if batch:
              posts.extend(batch)
              sources_used.append(label)
        except FuturesTimeout:
          for fut in futures:
            if fut.done():
              try:
                label, batch = fut.result()
                if batch and label not in sources_used:
                  posts.extend(batch)
                  sources_used.append(label)
              except Exception:
                pass
      posts = _dedupe_posts(posts)

    elif source == "hackernews":
      posts = hackernews.fetch_posts(topic_clean, count)
      if posts:
        sources_used.append("Hacker News")

    elif source == "news":
      posts = news.fetch_posts(topic_clean, count)
      if posts:
        sources_used.append("Google News")

    elif source == "lemmy":
      posts = lemmy.fetch_posts(topic_clean, count)
      if posts:
        sources_used.append("Lemmy")

    elif source == "twitter":
      if not twitter.has_credentials():
        return FetchResult(
          posts=[],
          source="unavailable",
          credible=False,
          message=(
            "Twitter/X is not configured. Add TWITTERAPI_IO_KEY (recommended) "
            "or TWITTER_BEARER_TOKEN in `.env`, or use the sidebar setup form. "
            "Get a free trial key at https://twitterapi.io/ — "
            "or an official token at https://developer.x.com/. "
            "Meanwhile, use Hacker News, Google News, or Lemmy (no key needed)."
          ),
        )
      posts = twitter.fetch_posts(topic_clean, count)
      if posts:
        provider = twitter.active_provider()
        label = "Twitter/X via twitterapi.io" if provider == "twitterapi.io" else "Twitter/X (official API)"
        sources_used.append(label)

    else:
      return FetchResult(
        posts=[],
        source="unavailable",
        credible=False,
        message=f"Unknown source '{source}'. Choose: all, hackernews, news, lemmy, twitter.",
      )

  except twitter.TwitterFetchError as exc:
    return FetchResult(
      posts=[],
      source="unavailable",
      credible=False,
      message=str(exc),
    )
  except Exception as exc:
    return FetchResult(
      posts=[],
      source="unavailable",
      credible=False,
      message=f"Failed to fetch posts: {exc}",
    )

  posts = posts[:count]

  if not posts:
    return FetchResult(
      posts=[],
      source=source,
      credible=False,
      message=(
        f"No public posts found for \"{topic_clean}\" on {SOURCE_LABELS.get(source, source)}. "
        "Try a different search term or another source."
      ),
    )

  source_label = " + ".join(sources_used) if sources_used else SOURCE_LABELS.get(source, source)
  return FetchResult(
    posts=posts,
    source=source,
    credible=True,
    message=f"Live data: {len(posts)} real public posts from {source_label}.",
    sources_used=sources_used,
  )
