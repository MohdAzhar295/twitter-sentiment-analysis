"""Fetch real latest posts from X (Twitter).

Supports two providers (first available wins):
1. TWITTERAPI_IO_KEY  -- twitterapi.io advanced search (Latest) -- easiest for new projects
2. TWITTER_BEARER_TOKEN -- official X API v2 recent search (pay-per-use / paid access)
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests
import tweepy

from config import get_twitter_bearer_token, get_twitterapi_io_key
from src.models import Post

# --- PART: API constants, timeouts, and retry settings ---
TWITTERAPI_IO_URL = "https://api.twitterapi.io/twitter/tweet/advanced_search"
REQUEST_TIMEOUT = 30
# twitterapi.io returns ~20 tweets/page; keep page count modest to avoid 429s
MAX_PAGES = 15
RETRY_STATUSES = {429, 500, 502, 503, 504}


# --- PART: Custom error for Twitter fetch failures ---
class TwitterFetchError(RuntimeError):
  """Raised when X/Twitter credentials exist but the request fails."""


# --- PART: Credential and active-provider detection ---
def has_credentials() -> bool:
  return bool(get_twitterapi_io_key() or get_twitter_bearer_token())


def active_provider() -> str | None:
  if get_twitterapi_io_key():
    return "twitterapi.io"
  if get_twitter_bearer_token():
    return "official_x_api"
  return None


# --- PART: Build search query string for the active provider ---
def _build_query(topic: str, *, provider: str | None = None) -> str:
  topic = topic.strip()
  if not topic:
    return ""

  # If user already provided operators, keep as-is.
  if any(op in topic for op in (":", "OR", "AND", '"')):
    return topic

  provider = provider or active_provider()
  if provider == "twitterapi.io":
    # Classic X advanced-search operators (twitterapi.io), not API v2 `-is:` syntax.
    phrase = f'"{topic}"' if " " in topic else topic
    return f"{phrase} lang:en -filter:nativeretweets"

  # Official X API v2 recent search operators
  phrase = f'"{topic}"' if " " in topic else topic
  return f"{phrase} lang:en -is:retweet"


# --- PART: Parse tweet timestamps from various formats ---
def _parse_created_at(value) -> datetime | None:
  if value is None:
    return None
  if isinstance(value, datetime):
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
  if isinstance(value, str):
    text = value.strip()
    try:
      return parsedate_to_datetime(text)
    except (TypeError, ValueError, IndexError):
      pass
    try:
      return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
      return None
  return None


# --- PART: HTTP helpers (error detail extraction and retry backoff) ---
def _response_detail(response: requests.Response) -> str:
  try:
    payload = response.json()
    if isinstance(payload, dict):
      return str(payload.get("message") or payload.get("error") or payload)[:240]
  except Exception:
    pass
  return (response.text or "")[:240]


def _retry_after_seconds(response: requests.Response, attempt: int) -> float:
  header = response.headers.get("Retry-After") or response.headers.get("retry-after")
  if header:
    try:
      return max(float(header), 1.0)
    except ValueError:
      pass
  # Exponential backoff: 2s, 4s, 8s...
  return float(2 ** attempt)


def _twitterapi_get(headers: dict, params: dict, *, max_retries: int = 4) -> requests.Response:
  last: requests.Response | None = None
  for attempt in range(1, max_retries + 1):
    try:
      response = requests.get(
        TWITTERAPI_IO_URL,
        headers=headers,
        params=params,
        timeout=REQUEST_TIMEOUT,
      )
    except requests.RequestException as exc:
      if attempt >= max_retries:
        raise TwitterFetchError(f"Could not reach twitterapi.io: {exc}") from exc
      time.sleep(float(2 ** attempt))
      continue

    last = response
    if response.status_code not in RETRY_STATUSES:
      return response
    if attempt >= max_retries:
      break
    time.sleep(_retry_after_seconds(response, attempt))

  assert last is not None
  return last


# --- PART: Validate a twitterapi.io key without burning much quota ---
def validate_twitterapi_io_key(api_key: str) -> tuple[bool, str]:
  """Lightweight auth check -- avoids burning search quota when possible."""
  key = (api_key or "").strip()
  if not key:
    return False, "API key is empty."

  # Prefer a cheap account endpoint if available; fall back to 1 search page.
  try:
    me = requests.get(
      "https://api.twitterapi.io/oapi/my/info",
      headers={"x-api-key": key},
      timeout=REQUEST_TIMEOUT,
    )
    if me.status_code in (200, 400):
      return True, "API key accepted by twitterapi.io."
    if me.status_code in (401, 403):
      return False, (
        "twitterapi.io rejected this key (401/403). "
        "Copy a fresh API key from https://twitterapi.io/ dashboard."
      )
  except requests.RequestException:
    pass

  try:
    response = requests.get(
      TWITTERAPI_IO_URL,
      headers={"x-api-key": key},
      params={"query": "AI", "queryType": "Latest"},
      timeout=REQUEST_TIMEOUT,
    )
  except requests.RequestException as exc:
    return False, f"Could not reach twitterapi.io: {exc}"

  if response.status_code in (200, 400):
    return True, "API key accepted by twitterapi.io."
  if response.status_code in (401, 403):
    detail = _response_detail(response)
    return False, (
      "twitterapi.io rejected this key (401/403). "
      "Copy a fresh API key from https://twitterapi.io/ dashboard "
      f"(not an official X bearer token). Details: {detail}"
    )
  if response.status_code == 429:
    return True, "API key looks valid (rate-limited on test call)."
  return False, f"Unexpected response {response.status_code}: {_response_detail(response)}"


# --- PART: Fetch tweets via twitterapi.io (paginated advanced search) ---
def _from_twitterapi_io(topic: str, count: int) -> list[Post]:
  api_key = get_twitterapi_io_key()
  headers = {"x-api-key": api_key}
  query = _build_query(topic, provider="twitterapi.io")
  posts: list[Post] = []
  cursor = ""
  # Cap requested volume: ~20 tweets/page; avoid hammering rate limits
  target = max(1, min(int(count), MAX_PAGES * 20))
  pages = 0

  while len(posts) < target and pages < MAX_PAGES:
    params = {
      "query": query,
      "queryType": "Latest",
    }
    if cursor:
      params["cursor"] = cursor

    response = _twitterapi_get(headers, params)
    pages += 1

    if response.status_code in (401, 403):
      detail = _response_detail(response)
      raise TwitterFetchError(
        "TwitterAPI.io rejected the API key (401/403). "
        "Open the sidebar -> Update Twitter/X key, paste a fresh key from "
        f"https://twitterapi.io/ (dashboard API key only). Details: {detail}"
      )
    if response.status_code == 429:
      # Return whatever we already collected instead of hard-failing mid-run
      if posts:
        break
      raise TwitterFetchError(
        "TwitterAPI.io rate limit hit. Wait ~30-60 seconds, then try again "
        "with fewer posts (try 40-80)."
      )
    if response.status_code >= 400:
      detail = _response_detail(response)
      raise TwitterFetchError(f"TwitterAPI.io error {response.status_code}: {detail}")

    payload = response.json()
    tweets = payload.get("tweets") or []
    if not tweets:
      break

    for tweet in tweets:
      if tweet.get("retweeted_tweet"):
        continue
      text = (tweet.get("text") or "").strip()
      if not text:
        continue
      author = ((tweet.get("author") or {}).get("userName")) or "unknown"
      posts.append(
        Post(
          id=str(tweet.get("id") or ""),
          text=text,
          author=author,
          source="twitter",
          likes=int(tweet.get("likeCount") or 0),
          replies=int(tweet.get("replyCount") or 0),
          created_at=_parse_created_at(tweet.get("createdAt")),
          url=tweet.get("url") or f"https://x.com/{author}/status/{tweet.get('id')}",
        )
      )
      if len(posts) >= target:
        break

    if not payload.get("has_next_page"):
      break
    next_cursor = payload.get("next_cursor") or ""
    if not next_cursor or next_cursor == cursor:
      break
    cursor = next_cursor
    # Small pause between pages reduces 429s on free/trial keys
    time.sleep(0.35)

  return posts[:target]


# --- PART: Fetch tweets via official X API v2 (tweepy recent search) ---
def _from_official_x_api(topic: str, count: int) -> list[Post]:
  bearer = get_twitter_bearer_token()
  client = tweepy.Client(bearer_token=bearer, wait_on_rate_limit=False)
  query = _build_query(topic, provider="official_x_api")
  posts: list[Post] = []
  next_token = None

  while len(posts) < count:
    remaining = count - len(posts)
    batch_size = max(10, min(100, remaining))
    kwargs: dict = {
      "query": query,
      "max_results": batch_size,
      "tweet_fields": ["created_at", "public_metrics", "author_id", "lang"],
      "expansions": ["author_id"],
      "user_fields": ["username"],
    }
    if next_token:
      kwargs["next_token"] = next_token

    try:
      response = client.search_recent_tweets(**kwargs)
    except tweepy.TooManyRequests as exc:
      raise TwitterFetchError(
        "Official X API rate limit exceeded. Wait 15 minutes or lower post count."
      ) from exc
    except tweepy.Unauthorized as exc:
      raise TwitterFetchError(
        "Official X API bearer token is invalid. "
        "Create a new token at https://developer.x.com/ and update TWITTER_BEARER_TOKEN."
      ) from exc
    except tweepy.Forbidden as exc:
      raise TwitterFetchError(
        "Official X API denied recent search (403). "
        "Your app plan may not include search -- use TWITTERAPI_IO_KEY instead "
        "(free trial at https://twitterapi.io/), or upgrade at https://developer.x.com/."
      ) from exc
    except tweepy.TweepyException as exc:
      raise TwitterFetchError(f"Official X API request failed: {exc}") from exc

    if not response.data:
      break

    users = {
      user.id: user.username
      for user in (response.includes.get("users", []) if response.includes else [])
    }

    for tweet in response.data:
      metrics = tweet.public_metrics or {}
      author = users.get(tweet.author_id, "unknown")
      posts.append(
        Post(
          id=str(tweet.id),
          text=tweet.text,
          author=author,
          source="twitter",
          likes=metrics.get("like_count", 0),
          replies=metrics.get("reply_count", 0),
          created_at=tweet.created_at,
          url=f"https://x.com/{author}/status/{tweet.id}",
        )
      )

    next_token = response.meta.get("next_token") if response.meta else None
    if not next_token:
      break

  return posts[:count]


# --- PART: Public entry point (pick provider and fetch) ---
def fetch_posts(topic: str, count: int) -> list[Post]:
  """Fetch latest real X posts for a topic. Raises TwitterFetchError on API failure."""
  if not has_credentials():
    return []

  provider = active_provider()
  if provider == "twitterapi.io":
    return _from_twitterapi_io(topic, count)
  return _from_official_x_api(topic, count)
