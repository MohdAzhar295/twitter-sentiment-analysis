"""CLI entry point for public sentiment analysis."""

# --- PART: Imports ---
import argparse

from config import DEFAULT_POST_COUNT
from src.fetcher import fetch_posts, SOURCE_LABELS
from src.analyzer import analyze_posts, get_sentiment_distribution
from src.reporter import generate_topic_brief


# --- PART: CLI argument parser and main workflow ---
def main():
  parser = argparse.ArgumentParser(description="Analyze public sentiment on a topic from real posts.")
  parser.add_argument("topic", help="Topic to analyze")
  parser.add_argument("-n", "--count", type=int, default=DEFAULT_POST_COUNT, help="Number of posts")
  parser.add_argument(
    "-s",
    "--source",
    choices=["all", "hackernews", "lemmy", "twitter"],
    default="all",
    help="Data source (default: all free sources)",
  )
  args = parser.parse_args()

  print(f"\nAnalyzing sentiment for: {args.topic}")
  print(f"Source: {SOURCE_LABELS.get(args.source, args.source)}")
  print("-" * 50)

  # Fetch live posts from the chosen source(s)
  result = fetch_posts(args.topic, count=args.count, source=args.source)

  if not result.posts:
    print(f"\nError: {result.message}")
    return 1

  # Analyze sentiment and print summary to terminal
  df = analyze_posts(result.posts)
  distribution = get_sentiment_distribution(df)
  brief = generate_topic_brief(args.topic, df, distribution, source_note=result.message)

  print(f"\n{result.message}")
  print(f"\nPosts analyzed: {len(df)}")
  print("\nSentiment breakdown:")
  print(f"  Positive: {distribution['positive']}%")
  print(f"  Negative: {distribution['negative']}%")
  print(f"  Neutral:  {distribution['neutral']}%")
  print(f"\n{brief.replace('**', '')}")
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
