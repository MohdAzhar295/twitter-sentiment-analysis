"""Fetch public news headlines via Google News RSS (no API key required)."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape

import requests

from src.models import Post

# --- PART: Google News RSS search endpoint ---
API_URL = "https://news.google.com/rss/search"
HEADERS = {
  "User-Agent": "Mozilla/5.0 (compatible; public-sentiment-analysis/1.0)",
}
_TAG_RE = re.compile(r"<[^>]+>")


# --- PART: Strip HTML tags from RSS descriptions ---
def _clean_html(value: str) -> str:
  text = _TAG_RE.sub(" ", unescape(value or ""))
  return " ".join(text.split()).strip()


# --- PART: Convert one RSS <item> into a Post ---
def _post_from_item(item: ET.Element, index: int) -> Post | None:
  title = _clean_html(item.findtext("title") or "")
  description = _clean_html(item.findtext("description") or "")
  link = (item.findtext("link") or "").strip()
  source_name = _clean_html(item.findtext("source") or "Google News")
  pub_date = item.findtext("pubDate")

  text = title
  if description and description.lower() not in title.lower():
    text = f"{title}. {description}" if title else description
  if not text or len(text) < 15:
    return None

  created_at = None
  if pub_date:
    try:
      created_at = parsedate_to_datetime(pub_date)
      if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    except Exception:
      created_at = None

  return Post(
    id=f"gnews_{index}_{abs(hash(link or text)) % 10_000_000}",
    text=text[:2000],
    author=source_name or "news",
    source="news",
    likes=0,
    replies=0,
    created_at=created_at,
    url=link or None,
  )


# --- PART: Search Google News RSS for recent public headlines ---
def fetch_posts(topic: str, count: int) -> list[Post]:
  posts: list[Post] = []
  try:
    response = requests.get(
      API_URL,
      params={
        "q": topic,
        "hl": "en-US",
        "gl": "US",
        "ceid": "US:en",
      },
      headers=HEADERS,
      timeout=12,
    )
    response.raise_for_status()
    root = ET.fromstring(response.text)
    channel = root.find("channel")
    if channel is None:
      return []

    for index, item in enumerate(channel.findall("item")):
      post = _post_from_item(item, index)
      if post:
        posts.append(post)
      if len(posts) >= count:
        break
  except (requests.RequestException, ET.ParseError):
    return []

  return posts[:count]
