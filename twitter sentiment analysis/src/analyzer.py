"""Sentiment analysis using VADER (default) or Twitter-RoBERTa (optional)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from src.models import Post

Engine = Literal["vader", "roberta"]
ROBERTA_MODEL = "cardiffnlp/twitter-roberta-base-sentiment-latest"

# --- PART: VADER analyzer singleton (loaded once at import) ---
_analyzer = SentimentIntensityAnalyzer()

# --- PART: RoBERTa pipeline (lazy-loaded on first use) ---
_roberta_pipeline = None
_roberta_import_error: str | None = None

_ROBERTA_LABEL_MAP = {
  "negative": "negative",
  "neutral": "neutral",
  "positive": "positive",
  "LABEL_0": "negative",
  "LABEL_1": "neutral",
  "LABEL_2": "positive",
}


# --- PART: SentimentResult -- scores for one piece of text ---
@dataclass
class SentimentResult:
  label: str
  compound: float
  positive: float
  negative: float
  neutral: float


# --- PART: Map compound score to positive / negative / neutral label ---
def classify_sentiment(compound: float) -> str:
  if compound >= 0.05:
    return "positive"
  if compound <= -0.05:
    return "negative"
  return "neutral"


# --- PART: Normalize RoBERTa labels to positive / negative / neutral ---
def _map_roberta_label(label: str) -> str:
  return _ROBERTA_LABEL_MAP.get(label, _ROBERTA_LABEL_MAP.get(label.lower(), "neutral"))


# --- PART: Lazy-load Hugging Face RoBERTa sentiment pipeline ---
def _get_roberta_pipeline():
  global _roberta_pipeline, _roberta_import_error

  if _roberta_pipeline is not None:
    return _roberta_pipeline

  try:
    from transformers import pipeline
  except ImportError as exc:
    _roberta_import_error = (
      "RoBERTa engine requires transformers and torch. "
      "Install with: pip install transformers torch"
    )
    raise ImportError(_roberta_import_error) from exc

  try:
    _roberta_pipeline = pipeline(
      "sentiment-analysis",
      model=ROBERTA_MODEL,
      tokenizer=ROBERTA_MODEL,
      top_k=None,
    )
  except Exception as exc:
    _roberta_import_error = (
      f"Failed to load {ROBERTA_MODEL}. "
      "Install with: pip install transformers torch"
    )
    raise ImportError(_roberta_import_error) from exc

  return _roberta_pipeline


# --- PART: Check whether RoBERTa dependencies are available ---
def roberta_available() -> bool:
  """Return True if transformers/torch can be imported for the RoBERTa engine."""
  if _roberta_pipeline is not None:
    return True
  if _roberta_import_error is not None:
    return False
  try:
    import transformers  # noqa: F401
    import torch  # noqa: F401
    return True
  except ImportError:
    return False


# --- PART: RoBERTa import error message (if any) ---
def get_roberta_import_error() -> str | None:
  return _roberta_import_error


# --- PART: Analyze a single text string with VADER ---
def _analyze_text_vader(text: str) -> SentimentResult:
  scores = _analyzer.polarity_scores(text)
  compound = scores["compound"]
  return SentimentResult(
    label=classify_sentiment(compound),
    compound=compound,
    positive=scores["pos"],
    negative=scores["neg"],
    neutral=scores["neu"],
  )


# --- PART: Analyze a single text string with Twitter-RoBERTa ---
def _analyze_text_roberta(text: str) -> SentimentResult:
  pipe = _get_roberta_pipeline()
  predictions = pipe(text[:512])[0]

  scores = {"positive": 0.0, "negative": 0.0, "neutral": 0.0}
  for item in predictions:
    label = _map_roberta_label(item["label"])
    scores[label] = float(item["score"])

  compound = scores["positive"] - scores["negative"]
  top_label = max(scores, key=scores.get)

  return SentimentResult(
    label=top_label,
    compound=compound,
    positive=scores["positive"],
    negative=scores["negative"],
    neutral=scores["neutral"],
  )


# --- PART: Analyze a single text string (engine-selectable) ---
def analyze_text(text: str, engine: Engine = "vader") -> SentimentResult:
  if engine == "roberta":
    return _analyze_text_roberta(text)
  return _analyze_text_vader(text)


# --- PART: Analyze all posts and return an enriched DataFrame ---
def analyze_posts(posts: list[Post], engine: Engine = "vader") -> pd.DataFrame:
  """Analyze sentiment for each post and return an enriched DataFrame."""
  rows = []
  for post in posts:
    result = analyze_text(post.text, engine=engine)
    rows.append(
      {
        "id": post.id,
        "text": post.text,
        "author": post.author,
        "source": post.source,
        "likes": post.likes,
        "replies": post.replies,
        "created_at": post.created_at,
        "url": post.url,
        "sentiment": result.label,
        "compound": result.compound,
        "pos_score": result.positive,
        "neg_score": result.negative,
        "neu_score": result.neutral,
      }
    )
  return pd.DataFrame(rows)


# --- PART: Compute percentage breakdown of sentiment labels ---
def get_sentiment_distribution(df: pd.DataFrame) -> dict[str, float]:
  """Return percentage breakdown of positive, negative, and neutral posts."""
  if df.empty:
    return {"positive": 0.0, "negative": 0.0, "neutral": 0.0}

  counts = df["sentiment"].value_counts()
  total = len(df)
  return {
    "positive": float(round(counts.get("positive", 0) / total * 100, 1)),
    "negative": float(round(counts.get("negative", 0) / total * 100, 1)),
    "neutral": float(round(counts.get("neutral", 0) / total * 100, 1)),
  }
