"""Streamlit UI for public sentiment analysis."""

# --- PART: Imports and dependencies ---
import streamlit as st
import plotly.graph_objects as go
import pandas as pd

from config import DEFAULT_POST_COUNT, MAX_POST_COUNT
from src.fetcher import fetch_posts, available_sources, SOURCE_LABELS
from src.analyzer import (
  analyze_posts,
  get_sentiment_distribution,
  roberta_available,
  get_roberta_import_error,
)
from src.reporter import generate_topic_brief, get_engagement_stats

# --- PART: Streamlit page configuration ---
st.set_page_config(
  page_title="Sentiment Analysis",
  page_icon="◈",
  layout="wide",
  initial_sidebar_state="expanded",
)

# --- PART: UI color palette for charts and styling ---
COLORS = {
  "positive": "#1F7A4D",
  "negative": "#C0392B",
  "neutral": "#6B7280",
  "ink": "#111827",
  "muted": "#6B7280",
  "surface": "#F7F5F1",
  "accent": "#0F4C5C",
}

# --- PART: Custom CSS for fonts, layout, and visual polish ---
st.markdown(
  """
  <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Instrument+Serif:ital@0;1&display=swap');

    html, body, [class*="css"] {
      font-family: "DM Sans", sans-serif;
    }

    .block-container {
      padding-top: 1.6rem;
      padding-bottom: 2.5rem;
      max-width: 1180px;
    }

    h1, h2, h3 {
      font-family: "Instrument Serif", Georgia, serif !important;
      letter-spacing: -0.02em;
      color: #111827 !important;
    }

    [data-testid="stSidebar"] {
      background: linear-gradient(180deg, #F7F5F1 0%, #EFEBE3 100%);
      border-right: 1px solid #E5E0D6;
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
      font-family: "DM Sans", sans-serif !important;
      font-weight: 600 !important;
      letter-spacing: 0 !important;
    }

    div[data-testid="stMetric"] {
      background: #FFFFFF;
      border: 1px solid #E8E4DC;
      border-radius: 12px;
      padding: 14px 16px;
    }

    div[data-testid="stMetric"] label {
      color: #6B7280 !important;
    }

    .hero-kicker {
      font-size: 0.78rem;
      font-weight: 600;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: #0F4C5C;
      margin-bottom: 0.35rem;
    }

    .hero-sub {
      color: #4B5563;
      font-size: 1.05rem;
      line-height: 1.55;
      max-width: 42rem;
      margin-bottom: 0.25rem;
    }

    .empty-panel {
      background: linear-gradient(135deg, #F7F5F1 0%, #EEF4F3 100%);
      border: 1px solid #E5E0D6;
      border-radius: 16px;
      padding: 2rem 1.75rem;
      margin-top: 0.75rem;
    }

    .empty-panel h3 {
      margin-top: 0 !important;
      margin-bottom: 0.4rem !important;
    }

    .source-row {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 0.9rem;
      margin-top: 1.1rem;
    }

    .source-item {
      background: #FFFFFF;
      border: 1px solid #E8E4DC;
      border-radius: 12px;
      padding: 1rem 1rem 0.9rem;
    }

    .source-item strong {
      display: block;
      color: #111827;
      margin-bottom: 0.25rem;
    }

    .source-item span {
      color: #6B7280;
      font-size: 0.92rem;
      line-height: 1.4;
    }

    .status-ok {
      color: #1F7A4D;
      font-size: 0.85rem;
      font-weight: 500;
    }

    @media (max-width: 900px) {
      .source-row {
        grid-template-columns: 1fr;
      }
    }
  </style>
  """,
  unsafe_allow_html=True,
)

# --- PART: Page header and hero text ---
sources = available_sources()
twitter_ready = bool(sources.get("twitter"))

st.markdown('<div class="hero-kicker">Live public opinion</div>', unsafe_allow_html=True)
st.title("Sentiment Analysis")
st.markdown(
  '<p class="hero-sub">Search a topic and measure how people are talking about it '
  "across Hacker News, Google News, Lemmy, and Twitter/X — using live posts, not sample data.</p>",
  unsafe_allow_html=True,
)

# --- PART: Sidebar controls (topic, source, post count, run button) ---
with st.sidebar:
  st.markdown("### Analyze")
  topic = st.text_input(
    "Topic",
    placeholder="e.g. climate change, AI regulation",
    help="Enter any topic, brand, event, or keyword.",
  )

  source_options = ["all", "hackernews", "news", "lemmy"]
  if twitter_ready:
    source_options.append("twitter")

  source = st.selectbox(
    "Source",
    source_options,
    index=0,
    format_func=lambda key: SOURCE_LABELS.get(key, key),
  )

  # Keep Twitter pulls modest by default to avoid provider rate limits
  default_count = 60 if source == "twitter" else DEFAULT_POST_COUNT
  post_count = st.slider(
    "Number of posts",
    min_value=20,
    max_value=MAX_POST_COUNT,
    value=min(default_count, MAX_POST_COUNT),
    step=10,
  )

  analyze_btn = st.button("Run analysis", type="primary", use_container_width=True)

  st.markdown("---")
  st.markdown("##### Sentiment engine")
  engine_options = ["vader", "roberta"]
  engine_labels = {
    "vader": "VADER (fast)",
    "roberta": "Twitter-RoBERTa",
  }
  roberta_ready = roberta_available()
  # Default to VADER (fast). RoBERTa is optional and slower.
  default_engine_index = 0
  sentiment_engine = st.radio(
    "Sentiment engine",
    engine_options,
    index=default_engine_index,
    format_func=lambda key: engine_labels[key],
    help="VADER is fast and rule-based. Twitter-RoBERTa is slower but tuned for social posts.",
    label_visibility="collapsed",
  )
  if sentiment_engine == "roberta" and not roberta_ready:
    st.caption(
      "Twitter-RoBERTa needs extra packages. "
      "Run: `pip install transformers torch`"
    )

  st.markdown("---")
  if twitter_ready:
    st.markdown('<p class="status-ok">Twitter/X connected</p>', unsafe_allow_html=True)
  else:
    st.caption("Twitter/X unavailable — Hacker News and Lemmy still work.")


# --- PART: Chart builders (pie and bar for sentiment distribution) ---
def _sentiment_charts(distribution: dict[str, float]) -> tuple[go.Figure, go.Figure]:
  labels = ["Positive", "Negative", "Neutral"]
  keys = ["positive", "negative", "neutral"]
  values = [distribution[k] for k in keys]
  colors = [COLORS[k] for k in keys]

  pie = go.Figure(
    data=[
      go.Pie(
        labels=labels,
        values=values,
        hole=0.58,
        marker=dict(colors=colors, line=dict(color="#FFFFFF", width=2)),
        textinfo="percent",
        textfont=dict(size=13, color=COLORS["ink"]),
        hovertemplate="%{label}: %{value:.1f}%<extra></extra>",
      )
    ]
  )
  pie.update_layout(
    showlegend=True,
    legend=dict(orientation="h", yanchor="bottom", y=-0.15, x=0.5, xanchor="center"),
    margin=dict(t=10, b=10, l=10, r=10),
    height=320,
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
  )

  bar = go.Figure(
    data=[
      go.Bar(
        x=labels,
        y=values,
        marker_color=colors,
        text=[f"{v:.1f}%" for v in values],
        textposition="outside",
        hovertemplate="%{x}: %{y:.1f}%<extra></extra>",
      )
    ]
  )
  bar.update_layout(
    yaxis_title="Share (%)",
    yaxis_range=[0, max(values + [10]) + 18],
    margin=dict(t=20, b=20, l=20, r=20),
    height=300,
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(showgrid=False),
    yaxis=dict(gridcolor="#EDE9E1", zeroline=False),
  )
  return pie, bar


# --- PART: Sentiment-over-time line chart (requires created_at timestamps) ---
def _sentiment_over_time_chart(df: pd.DataFrame) -> go.Figure | None:
  if "created_at" not in df.columns:
    return None

  ts = df.dropna(subset=["created_at"]).copy()
  if ts.empty:
    return None

  ts["created_at"] = pd.to_datetime(ts["created_at"], utc=True, errors="coerce")
  ts = ts.dropna(subset=["created_at"]).sort_values("created_at")
  if ts.empty:
    return None

  span = ts["created_at"].max() - ts["created_at"].min()
  if span.total_seconds() <= 0:
    return None

  if span.days >= 7:
    freq = "D"
  elif span.total_seconds() >= 6 * 3600:
    freq = "H"
  else:
    freq = "30min"

  ts = ts.set_index("created_at")
  buckets = ts.resample(freq)

  times = []
  positive_pct = []
  negative_pct = []
  neutral_pct = []
  compound_avg = []

  for bucket_start, group in buckets:
    if group.empty:
      continue
    total = len(group)
    counts = group["sentiment"].value_counts()
    times.append(bucket_start)
    positive_pct.append(round(counts.get("positive", 0) / total * 100, 1))
    negative_pct.append(round(counts.get("negative", 0) / total * 100, 1))
    neutral_pct.append(round(counts.get("neutral", 0) / total * 100, 1))
    compound_avg.append(round(group["compound"].mean(), 3))

  if not times:
    return None

  fig = go.Figure()
  fig.add_trace(
    go.Scatter(
      x=times,
      y=positive_pct,
      mode="lines+markers",
      name="Positive %",
      line=dict(color=COLORS["positive"], width=2),
      hovertemplate="%{x|%b %d, %H:%M}<br>Positive: %{y:.1f}%<extra></extra>",
    )
  )
  fig.add_trace(
    go.Scatter(
      x=times,
      y=negative_pct,
      mode="lines+markers",
      name="Negative %",
      line=dict(color=COLORS["negative"], width=2),
      hovertemplate="%{x|%b %d, %H:%M}<br>Negative: %{y:.1f}%<extra></extra>",
    )
  )
  fig.add_trace(
    go.Scatter(
      x=times,
      y=neutral_pct,
      mode="lines+markers",
      name="Neutral %",
      line=dict(color=COLORS["neutral"], width=2),
      hovertemplate="%{x|%b %d, %H:%M}<br>Neutral: %{y:.1f}%<extra></extra>",
    )
  )
  fig.add_trace(
    go.Scatter(
      x=times,
      y=compound_avg,
      mode="lines",
      name="Avg compound",
      yaxis="y2",
      line=dict(color=COLORS["accent"], width=2, dash="dot"),
      hovertemplate="%{x|%b %d, %H:%M}<br>Compound: %{y:.3f}<extra></extra>",
    )
  )
  fig.update_layout(
    xaxis_title="Time",
    yaxis_title="Share (%)",
    yaxis=dict(range=[0, 100], gridcolor="#EDE9E1"),
    yaxis2=dict(
      title="Avg compound",
      overlaying="y",
      side="right",
      range=[-1, 1],
      showgrid=False,
    ),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    margin=dict(t=30, b=40, l=20, r=20),
    height=360,
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    hovermode="x unified",
  )
  return fig


# --- PART: Analysis workflow (fetch, analyze, display results) ---
if analyze_btn:
  if not topic.strip():
    st.warning("Enter a topic to analyze.")
  else:
    with st.spinner(f"Fetching live posts about “{topic.strip()}”…"):
      result = fetch_posts(topic.strip(), count=post_count, source=source)

    if not result.posts:
      st.error(result.message)
    else:
      engine = sentiment_engine
      if engine == "roberta" and not roberta_ready:
        st.error(
          get_roberta_import_error()
          or "Twitter-RoBERTa is unavailable. Install with: pip install transformers torch"
        )
        engine = "vader"
        st.info("Falling back to VADER for this run.")

      spinner_label = f"Analyzing sentiment with {engine_labels[engine]}…"
      with st.spinner(spinner_label):
        try:
          df = analyze_posts(result.posts, engine=engine)
        except ImportError as exc:
          st.error(str(exc))
          st.stop()

      distribution = get_sentiment_distribution(df)
      brief = generate_topic_brief(topic.strip(), df, distribution, source_note=result.message)
      engagement = get_engagement_stats(df)

      st.caption(result.message)

      m1, m2, m3, m4 = st.columns(4)
      m1.metric("Posts", len(df))
      m2.metric("Positive", f"{distribution['positive']}%")
      m3.metric("Negative", f"{distribution['negative']}%")
      m4.metric("Neutral", f"{distribution['neutral']}%")

      time_chart = _sentiment_over_time_chart(df)
      if time_chart is not None:
        st.subheader("Sentiment over time")
        st.plotly_chart(time_chart, use_container_width=True)
      else:
        st.info(
          "Timestamp data is missing for these posts, so a sentiment-over-time chart "
          "cannot be shown. Distribution charts below are still available."
        )

      left, right = st.columns([1.05, 0.95], gap="large")
      pie, bar = _sentiment_charts(distribution)

      with left:
        st.subheader("Opinion mix")
        st.plotly_chart(pie, use_container_width=True)
        st.plotly_chart(bar, use_container_width=True)

      with right:
        st.subheader("Brief")
        st.markdown(brief)

        st.markdown("##### Engagement")
        eng_cols = st.columns(3)
        for i, (sentiment, label) in enumerate(
          [("positive", "Supporters"), ("negative", "Critics"), ("neutral", "Neutral")]
        ):
          stats = engagement.get(sentiment, {})
          with eng_cols[i]:
            st.markdown(f"**{label}**")
            st.caption(f"{stats.get('count', 0)} posts")
            st.caption(f"Avg likes {stats.get('avg_likes', 0)}")
            st.caption(f"Avg replies {stats.get('avg_replies', 0)}")

      st.subheader("Posts")
      display_cols = ["text", "sentiment", "compound", "source", "likes", "replies", "author"]
      if "url" in df.columns:
        display_cols.append("url")

      display_df = df[display_cols].copy()
      display_df = display_df.rename(
        columns={
          "text": "Post",
          "sentiment": "Sentiment",
          "compound": "Score",
          "source": "Source",
          "likes": "Likes",
          "replies": "Replies",
          "author": "Author",
          "url": "URL",
        }
      )

      filter_cols = st.columns([2, 1])
      with filter_cols[0]:
        sentiment_filter = st.multiselect(
          "Filter sentiment",
          options=["positive", "negative", "neutral"],
          default=["positive", "negative", "neutral"],
          label_visibility="collapsed",
          placeholder="Filter by sentiment",
        )
      filtered = display_df[display_df["Sentiment"].isin(sentiment_filter)]
      st.dataframe(filtered, use_container_width=True, hide_index=True, height=420)

# --- PART: Empty state shown before user runs analysis ---
else:
  twitter_blurb = (
    "Latest public posts from X"
    if twitter_ready
    else "Connect later via .env if needed"
  )
  st.markdown(
    f"""
    <div class="empty-panel">
      <h3>Start with a topic</h3>
      <p style="color:#4B5563; margin:0 0 0.2rem 0;">
        Use the sidebar: enter a topic, pick a source, then run analysis.
        Results include sentiment mix, a short brief, and the underlying posts.
      </p>
      <div class="source-row">
        <div class="source-item">
          <strong>Hacker News</strong>
          <span>Tech and news discussion from real stories and comments.</span>
        </div>
        <div class="source-item">
          <strong>Google News</strong>
          <span>Live headlines from Google News RSS (no API key needed).</span>
        </div>
        <div class="source-item">
          <strong>Lemmy</strong>
          <span>Public forum posts and replies across communities.</span>
        </div>
        <div class="source-item">
          <strong>Twitter / X</strong>
          <span>{twitter_blurb}.</span>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
  )
