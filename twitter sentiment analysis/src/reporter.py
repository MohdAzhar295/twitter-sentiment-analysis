"""Generate topic briefs and opinion summaries from analyzed posts."""

from __future__ import annotations

import pandas as pd


# --- PART: Pick top example posts for a given sentiment ---
def _top_posts_by_sentiment(df: pd.DataFrame, sentiment: str, n: int = 3) -> list[str]:
  subset = df[df["sentiment"] == sentiment].copy()
  if subset.empty:
    return []
  subset = subset.sort_values("compound", key=abs, ascending=False)
  subset = subset.drop_duplicates(subset=["text"], keep="first")
  return subset.head(n)["text"].tolist()


# --- PART: Build a human-readable markdown brief about public opinion ---
def generate_topic_brief(
  topic: str,
  df: pd.DataFrame,
  distribution: dict[str, float],
  *,
  source_note: str = "",
) -> str:
  """Build a human-readable brief about public opinion on the topic."""
  total = len(df)
  if total == 0:
    return f"No posts available to analyze for '{topic}'."

  pos_pct = distribution["positive"]
  neg_pct = distribution["negative"]
  neu_pct = distribution["neutral"]

  dominant = max(distribution, key=distribution.get)
  dominant_pct = distribution[dominant]

  if dominant == "positive":
    tone = "largely favorable"
  elif dominant == "negative":
    tone = "largely critical"
  else:
    tone = "mixed and divided"

  brief_parts = []

  if source_note:
    brief_parts.extend([f"_{source_note}_", ""])

  brief_parts.extend(
    [
      f"**Public opinion on \"{topic}\"** — analyzed from {total} real public posts.",
      "",
      f"Overall sentiment is **{tone}**, with **{dominant_pct}%** leaning {dominant}.",
      "",
      "| Side | Share of opinion |",
      "|------|------------------|",
      f"| Positive (supportive) | **{pos_pct}%** |",
      f"| Negative (critical) | **{neg_pct}%** |",
      f"| Neutral (undecided) | **{neu_pct}%** |",
    ]
  )

  pos_posts = _top_posts_by_sentiment(df, "positive")
  neg_posts = _top_posts_by_sentiment(df, "negative")

  if pos_posts:
    brief_parts.extend(["", "**What supporters are saying:**"])
    for text in pos_posts:
      brief_parts.append(f'- "{text[:280]}{"..." if len(text) > 280 else ""}"')

  if neg_posts:
    brief_parts.extend(["", "**What critics are saying:**"])
    for text in neg_posts:
      brief_parts.append(f'- "{text[:280]}{"..." if len(text) > 280 else ""}"')

  if pos_pct > neg_pct + 15:
    brief_parts.extend(
      [
        "",
        f"**Takeaway:** Public discourse around {topic} skews positive. "
        f"Supporters outnumber critics by roughly {pos_pct - neg_pct:.0f} percentage points.",
      ]
    )
  elif neg_pct > pos_pct + 15:
    brief_parts.extend(
      [
        "",
        f"**Takeaway:** Public discourse around {topic} skews negative. "
        f"Critics outnumber supporters by roughly {neg_pct - pos_pct:.0f} percentage points.",
      ]
    )
  else:
    brief_parts.extend(
      [
        "",
        f"**Takeaway:** Opinion on {topic} is split. "
        f"No clear majority — debate remains active across all sides.",
      ]
    )

  return "\n".join(brief_parts)


# --- PART: Aggregate likes and replies by sentiment group ---
def get_engagement_stats(df: pd.DataFrame) -> dict:
  """Aggregate engagement metrics by sentiment."""
  if df.empty:
    return {}

  stats = {}
  for sentiment in ["positive", "negative", "neutral"]:
    subset = df[df["sentiment"] == sentiment]
    stats[sentiment] = {
      "count": len(subset),
      "avg_likes": round(subset["likes"].mean(), 1) if len(subset) else 0,
      "avg_replies": round(subset["replies"].mean(), 1) if len(subset) else 0,
    }
  return stats
