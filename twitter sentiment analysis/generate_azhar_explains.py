"""Generate azhar explains.pdf -- dense project documentation for viva and review."""

from __future__ import annotations

import unicodedata
from pathlib import Path

from fpdf import FPDF

PROJECT_DIR = Path(__file__).parent
OUTPUT_PATH = PROJECT_DIR / "azhar explains.pdf"

FONT_BODY = "Helvetica"
FONT_CODE = "Courier"


def ascii_safe(text: str) -> str:
    """Replace common Unicode punctuation with ASCII equivalents."""
    replacements = {
        "\u2014": "--",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2026": "...",
        "\u2192": "->",
        "\u2190": "<-",
        "\u2022": "-",
        "\u00a0": " ",
        "\u25cf": "*",
        "\u2011": "-",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    normalized = unicodedata.normalize("NFKD", text)
    return normalized.encode("ascii", "replace").decode("ascii")


class DocPDF(FPDF):
    """Simple PDF with Helvetica body text and automatic page breaks."""

    def header(self) -> None:
        if self.page_no() > 1:
            self.set_font(FONT_BODY, "I", 9)
            self.set_text_color(100, 100, 100)
            self.cell(0, 8, ascii_safe("Azhar Explains - Twitter Sentiment Analysis"), align="R")
            self.ln(10)

    def footer(self) -> None:
        self.set_y(-15)
        self.set_font(FONT_BODY, "I", 9)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")

    def section_title(self, title: str) -> None:
        self.ln(4)
        self.set_font(FONT_BODY, "B", 14)
        self.set_text_color(15, 76, 92)
        self.multi_cell(0, 8, ascii_safe(title))
        self.ln(2)

    def subsection(self, title: str) -> None:
        self.ln(2)
        self.set_font(FONT_BODY, "B", 11)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 7, ascii_safe(title))
        self.ln(1)

    def subsubsection(self, title: str) -> None:
        self.ln(1)
        self.set_font(FONT_BODY, "B", 10)
        self.set_text_color(50, 50, 50)
        self.multi_cell(0, 6, ascii_safe(title))
        self.ln(0.5)

    def body_text(self, text: str) -> None:
        self.set_font(FONT_BODY, "", 10)
        self.set_text_color(40, 40, 40)
        self.multi_cell(0, 5.5, ascii_safe(text))
        self.ln(2)

    def bullet(self, text: str) -> None:
        self.set_font(FONT_BODY, "", 10)
        self.set_text_color(40, 40, 40)
        x = self.get_x()
        self.cell(6, 5.5, "-")
        self.set_x(x + 6)
        self.multi_cell(0, 5.5, ascii_safe(text))
        self.ln(1)

    def code_block(self, text: str) -> None:
        self.set_font(FONT_CODE, "", 9)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 5, ascii_safe(text))
        self.ln(2)

    def qa_block(self, question: str, answer: str) -> None:
        self.set_font(FONT_BODY, "B", 10)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 5.5, ascii_safe(f"Q: {question}"))
        self.set_font(FONT_BODY, "", 10)
        self.set_text_color(50, 50, 50)
        self.set_x(self.l_margin)
        self.multi_cell(0, 5.5, ascii_safe(f"A: {answer}"))
        self.ln(2)

    def func_doc(self, name: str, desc: str) -> None:
        self.set_font(FONT_BODY, "B", 10)
        self.set_text_color(20, 20, 20)
        self.multi_cell(0, 5.5, ascii_safe(name))
        self.set_font(FONT_BODY, "", 10)
        self.set_text_color(45, 45, 45)
        self.set_x(self.l_margin)
        self.multi_cell(0, 5.5, ascii_safe(desc))
        self.ln(1)


VIVA_QUESTIONS: list[tuple[str, str]] = [
    (
        "What is the main purpose of this project?",
        "To measure public sentiment on any topic using live posts from Hacker News, "
        "Google News RSS, Lemmy, and optionally Twitter/X. No demo or fake data is used.",
    ),
    (
        "Why offer both VADER and Twitter-RoBERTa engines?",
        "VADER is the default: fast, rule-based, no GPU, ideal for quick runs. "
        "Twitter-RoBERTa (cardiffnlp/twitter-roberta-base-sentiment-latest) is optional "
        "for better accuracy on social text when transformers and torch are installed.",
    ),
    (
        "What was the default_engine_index bug and how was it fixed?",
        "The Streamlit sidebar radio for sentiment engine must use index=0 so VADER is "
        "selected by default. Previously a wrong index could pre-select RoBERTa. "
        "app.py now sets default_engine_index = 0 explicitly before st.radio().",
    ),
    (
        "What does the compound score mean?",
        "A single number from -1 (most negative) to +1 (most positive). "
        "VADER combines pos, neg, and neu into compound. RoBERTa uses positive minus negative.",
    ),
    (
        "How are posts classified as positive, negative, or neutral?",
        "VADER: compound >= 0.05 is positive, <= -0.05 is negative, otherwise neutral. "
        "RoBERTa: highest probability label among positive, negative, neutral.",
    ),
    (
        "What is the Post dataclass?",
        "A standard container for one fetched item: id, text, author, source, "
        "likes, replies, created_at, url.",
    ),
    (
        "What is FetchResult used for?",
        "It wraps fetch outcomes: posts list, source key, credible flag, human message, "
        "and sources_used list for the UI or CLI.",
    ),
    (
        "Which sources need no API key?",
        "Hacker News (Algolia API), Google News (public RSS feed), and Lemmy (public instance APIs).",
    ),
    (
        "Why Lemmy instead of Reddit?",
        "Reddit API access is restricted and often blocked for student projects. "
        "Lemmy is a federated forum with free public search APIs on lemmy.world and programming.dev.",
    ),
    (
        "How does source=all fetch work?",
        "fetcher.py splits the count three ways and uses ThreadPoolExecutor with 3 workers "
        "to fetch Hacker News, Google News, and Lemmy in parallel. Results merge and dedupe.",
    ),
    (
        "Why use ThreadPoolExecutor for parallel fetch?",
        "Each source is a separate HTTP API. Parallel requests cut total wait time and "
        "one slow source does not block the others (_safe_fetch catches per-source errors).",
    ),
    (
        "How does Google News RSS work in this project?",
        "src/sources/news.py calls news.google.com/rss/search with the topic, parses XML "
        "items into Post objects with title, description, pubDate, and link. No API key needed.",
    ),
    (
        "What is twitterapi.io and why is it recommended?",
        "A third-party API for latest tweets with cursor pagination. Easier setup than "
        "official X API; free trial credits at twitterapi.io.",
    ),
    (
        "What happens if Twitter credentials are missing?",
        "Twitter is hidden from the Streamlit source dropdown. HN, Google News, and Lemmy still work.",
    ),
    (
        "How does Hacker News search work?",
        "GET requests to hn.algolia.com/api/v1/search with query and pagination (up to 5 pages). "
        "Story titles, text, and comments become Post objects.",
    ),
    (
        "How does Lemmy search work?",
        "Queries lemmy.world and programming.dev via /api/v3/search for Posts and Comments. "
        "Local dedupe by 120-char text prefix.",
    ),
    (
        "What does generate_topic_brief produce?",
        "A markdown summary: overall tone, percentage table, example supporter and critic quotes, "
        "and a takeaway sentence.",
    ),
    (
        "What engagement stats are shown?",
        "Per sentiment group: post count, average likes, average replies.",
    ),
    (
        "What is the role of app.py vs main.py?",
        "app.py is the Streamlit web UI on port 8501 with charts and engine selection. "
        "main.py is the CLI. Both share fetcher, analyzer, and reporter.",
    ),
    (
        "What charts does the Streamlit UI show?",
        "Plotly donut pie, bar chart for sentiment mix, optional sentiment-over-time line chart "
        "(positive %, negative %, neutral %, avg compound on dual y-axes), plus a post table.",
    ),
    (
        "What is the sentiment-over-time chart?",
        "_sentiment_over_time_chart() in app.py resamples posts by time (30min, hourly, or daily "
        "buckets) and plots sentiment trends when created_at timestamps exist.",
    ),
    (
        "How are duplicate posts removed?",
        "fetcher._dedupe_posts uses first 160 chars of normalized lowercase text. "
        "Lemmy also dedupes locally by 120-char prefix.",
    ),
    (
        "What are DEFAULT_POST_COUNT and MAX_POST_COUNT?",
        "100 is the default fetch size in config.py; 300 is the maximum Streamlit slider value.",
    ),
    (
        "What errors can Twitter fetching raise?",
        "TwitterFetchError for bad keys, rate limits (429), forbidden search (403), "
        "or network failures. fetcher catches it and returns a friendly message.",
    ),
    (
        "Is the data real-time?",
        "Yes. Each analysis run fetches fresh posts from public APIs. Nothing is cached.",
    ),
    (
        "What RoBERTa model does the project use?",
        "cardiffnlp/twitter-roberta-base-sentiment-latest, loaded lazily via Hugging Face pipeline.",
    ),
    (
        "What packages are needed for RoBERTa?",
        "transformers (>=4.40,<5) and torch (>=2.2,<3) listed in requirements.txt. "
        "First run downloads the model weights from Hugging Face.",
    ),
    (
        "What does start.bat do for port 8501?",
        "Creates/activates .venv, installs requirements.txt if needed, then runs "
        "streamlit run app.py --server.port 8501 --server.address 127.0.0.1.",
    ),
    (
        "Does the CLI support Google News as a standalone source?",
        "Not yet. main.py choices are all, hackernews, lemmy, twitter. Google News is included "
        "when source=all and is selectable in the Streamlit UI as source=news.",
    ),
    (
        "What is classify_sentiment()?",
        "Maps VADER compound score to positive/negative/neutral using +/- 0.05 thresholds.",
    ),
    (
        "What is roberta_available()?",
        "Returns True if transformers and torch can be imported. Used to show RoBERTa option "
        "and warn in sidebar when packages are missing.",
    ),
    (
        "Why cap Twitter post count at 60 by default in Streamlit?",
        "Twitter providers have rate limits. Default slider is 60 for twitter source vs 100 for others.",
    ),
    (
        "What is _safe_fetch()?",
        "Wrapper that catches exceptions from any single source fetch so parallel runs continue.",
    ),
    (
        "What User-Agent headers are sent?",
        "public-sentiment-analysis/1.0 for HN and Lemmy; Mozilla-compatible string for Google News RSS.",
    ),
    (
        "How does validate_twitterapi_io_key work?",
        "Lightweight auth check via /oapi/my/info or a minimal search call without burning much quota.",
    ),
    (
        "What happens when RoBERTa is selected but not installed?",
        "app.py shows error, falls back to VADER for that run, and displays pip install instructions.",
    ),
]


def build_pdf() -> Path:
    pdf = DocPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # --- Title page ---
    pdf.ln(30)
    pdf.set_font(FONT_BODY, "B", 24)
    pdf.set_text_color(15, 76, 92)
    pdf.multi_cell(0, 12, "Azhar Explains", align="C")
    pdf.ln(4)
    pdf.set_font(FONT_BODY, "", 16)
    pdf.set_text_color(50, 50, 50)
    pdf.multi_cell(0, 10, "Twitter Sentiment Analysis", align="C")
    pdf.ln(20)
    pdf.set_font(FONT_BODY, "I", 11)
    pdf.multi_cell(
        0,
        6,
        ascii_safe(
            "Complete dense guide: purpose, dual engines (VADER + RoBERTa), multi-source fetch "
            "(HN, Google News RSS, Lemmy, Twitter), sentiment-over-time chart, Streamlit UI on "
            "port 8501, every module and function, configuration, how to run, 35 viva Q&A, "
            "and improvement ideas. Generated with fpdf2 Helvetica, ASCII-safe text only."
        ),
        align="C",
    )

    # --- 1. Purpose ---
    pdf.add_page()
    pdf.section_title("1. Purpose and Problem Statement")
    pdf.body_text(
        "This project measures public sentiment on any topic using real posts from the internet. "
        "You enter a topic (for example: climate change, AI regulation, or a brand name) and the "
        "app fetches live public content, scores each item as positive, negative, or neutral, and "
        "shows charts plus a written summary."
    )
    pdf.body_text(
        "Data sources: Hacker News (tech and news discussion via Algolia), Google News (headlines "
        "via public RSS -- added because it needs no API key), Lemmy (forum posts and comments -- "
        "used instead of Reddit because Reddit API access is blocked or restricted for many student "
        "projects), and optionally Twitter/X (latest tweets when credentials are configured)."
    )
    pdf.body_text(
        "The project never uses fake or demo data. Every post comes from a real public API or RSS "
        "feed at fetch time. There is no database cache; each Run analysis click triggers fresh HTTP requests."
    )

    pdf.subsection("Recent fixes and design decisions")
    pdf.bullet(
        "default_engine_index bug fixed: Streamlit sidebar now sets default_engine_index = 0 so "
        "VADER (fast) is always the default engine, not RoBERTa."
    )
    pdf.bullet(
        "Google News RSS added as a free headline source via news.google.com/rss/search."
    )
    pdf.bullet(
        "Reddit removed; Lemmy (lemmy.world, programming.dev) provides forum-style public posts."
    )
    pdf.bullet(
        "RoBERTa engine requires transformers and torch in requirements.txt for Hugging Face pipeline."
    )
    pdf.bullet(
        "Streamlit runs on fixed port 8501 via start.bat to avoid clashes with other local apps."
    )

    # --- 2. Features ---
    pdf.section_title("2. Key Features")
    pdf.bullet("Multi-source fetch: Hacker News, Google News RSS, Lemmy, optional Twitter/X.")
    pdf.bullet(
        "Parallel fetch (source=all): ThreadPoolExecutor runs HN, Google News, and Lemmy "
        "simultaneously with a 25-second timeout and per-source error isolation."
    )
    pdf.bullet(
        "Dual sentiment engines: VADER (default, fast, rule-based) or Twitter-RoBERTa "
        "(transformer, tuned for social posts). Sidebar radio in app.py; CLI uses VADER only."
    )
    pdf.bullet(
        "Sentiment-over-time chart: Plotly line chart when posts have created_at timestamps "
        "(resampled to 30min, hourly, or daily buckets based on time span)."
    )
    pdf.bullet("Opinion mix charts: Plotly donut pie and bar chart for positive/negative/neutral %.")
    pdf.bullet("Topic brief: auto-generated markdown with tone, percentages, example quotes, takeaway.")
    pdf.bullet("Engagement stats: average likes and replies grouped by sentiment.")
    pdf.bullet("Filterable post table in Streamlit with sentiment multiselect.")
    pdf.bullet("CLI mode via main.py or start.bat cli for terminal-based analysis.")
    pdf.bullet("Empty-state hero panel explaining each source before first analysis run.")

    # --- 3. Tech stack ---
    pdf.section_title("3. Technology Stack")
    pdf.bullet("Streamlit (app.py): web dashboard on port 8501 with sidebar controls and charts.")
    pdf.bullet("VADER (vaderSentiment): default rule-based sentiment analyzer for social text.")
    pdf.bullet(
        "Twitter-RoBERTa: cardiffnlp/twitter-roberta-base-sentiment-latest via Hugging Face "
        "transformers and torch (listed in requirements.txt)."
    )
    pdf.bullet("Plotly: interactive pie, bar, and sentiment-over-time line charts.")
    pdf.bullet("pandas: tabular data for analyzed posts and statistics.")
    pdf.bullet("requests: HTTP calls to Hacker News, Lemmy, Google News RSS, and twitterapi.io.")
    pdf.bullet("tweepy: official X/Twitter API v2 client (optional bearer token path).")
    pdf.bullet("python-dotenv: load TWITTERAPI_IO_KEY and TWITTER_BEARER_TOKEN from .env.")
    pdf.bullet("concurrent.futures.ThreadPoolExecutor: parallel multi-source fetching.")
    pdf.bullet("argparse: command-line interface in main.py.")
    pdf.bullet("xml.etree.ElementTree: parse Google News RSS XML responses.")
    pdf.bullet("fpdf2: generates this PDF documentation (Helvetica, ASCII-safe).")

    # --- 4. Architecture ---
    pdf.section_title("4. Architecture and Data Flow")
    pdf.body_text(
        "The pipeline has four stages. Each stage is a separate Python module "
        "so responsibilities stay clear."
    )
    pdf.subsection("Stage 1: Sources (fetch)")
    pdf.body_text(
        "src/sources/hackernews.py, news.py, lemmy.py, and twitter.py each know how to "
        "talk to one platform. They return a list of Post objects."
    )
    pdf.subsection("Stage 2: Fetcher (orchestrate)")
    pdf.body_text(
        "src/fetcher.py picks the right source(s), runs parallel fetch for source=all, "
        "merges results, removes duplicates via _dedupe_posts, and wraps everything in FetchResult."
    )
    pdf.subsection("Stage 3: Analyzer (VADER or RoBERTa)")
    pdf.body_text(
        "src/analyzer.py runs the selected engine on each post text. VADER uses "
        "SentimentIntensityAnalyzer. RoBERTa lazy-loads a Hugging Face pipeline. "
        "Both add sentiment labels and scores to a pandas DataFrame."
    )
    pdf.subsection("Stage 4: Reporter + UI")
    pdf.body_text(
        "src/reporter.py writes a human-readable brief and engagement stats. "
        "app.py (Streamlit) or main.py (CLI) displays the output."
    )
    pdf.code_block(
        "User topic -> fetcher.fetch_posts() -> source modules (parallel when all) -> Post list\n"
        "Post list -> analyzer.analyze_posts(engine) -> DataFrame with sentiment columns\n"
        "DataFrame -> reporter.generate_topic_brief() + get_engagement_stats()\n"
        "           -> Streamlit charts (pie, bar, over-time) + markdown brief + table"
    )

    pdf.subsection("Parallel fetch detail (source=all)")
    pdf.body_text(
        "When source=all, fetcher.py splits count into thirds (minimum 15 per source for HN and "
        "Google News, remainder for Lemmy). ThreadPoolExecutor(max_workers=3) submits _safe_fetch "
        "jobs. as_completed collects results with a 25s timeout. Partial results are kept if one "
        "source times out. Posts dedupe by 160-char normalized prefix, then truncate to requested count."
    )

    # --- 5. Every file ---
    pdf.add_page()
    pdf.section_title("5. Every Folder and File Role")

    pdf.subsection("Root folder: twitter sentiment analysis/")
    pdf.bullet(
        "app.py - Streamlit web app. Sidebar: topic, source, post count, VADER/RoBERTa radio, "
        "Run analysis. Shows metrics, sentiment-over-time chart, pie/bar charts, brief, table."
    )
    pdf.bullet(
        "main.py - CLI entry. Run: python main.py \"topic\" [-n 100] [-s all|hackernews|lemmy|twitter]."
    )
    pdf.bullet("config.py - Loads .env, DEFAULT_POST_COUNT=100, MAX_POST_COUNT=300, credential helpers.")
    pdf.bullet(
        "requirements.txt - streamlit, tweepy, vaderSentiment, pandas, python-dotenv, "
        "plotly, requests, transformers, torch."
    )
    pdf.bullet(".env - Secret API keys (not committed). Copy from .env.example.")
    pdf.bullet(".env.example - Template for TWITTERAPI_IO_KEY and TWITTER_BEARER_TOKEN.")
    pdf.bullet(
        "start.bat - Windows launcher. Creates venv, installs deps, runs Streamlit on "
        "http://127.0.0.1:8501 or CLI via start.bat cli."
    )
    pdf.bullet("generate_azhar_explains.py - This script. Builds azhar explains.pdf.")
    pdf.bullet("azhar explains.pdf - Project documentation (output of this script).")

    pdf.subsection("src/ folder (core logic)")
    pdf.bullet("src/models.py - Post and FetchResult dataclasses.")
    pdf.bullet(
        "src/fetcher.py - Routes fetch requests, parallel ThreadPoolExecutor for source=all, "
        "deduplication, SOURCE_LABELS, available_sources()."
    )
    pdf.bullet(
        "src/analyzer.py - VADER default and optional Twitter-RoBERTa. "
        "analyze_posts(), get_sentiment_distribution(), roberta_available()."
    )
    pdf.bullet("src/reporter.py - generate_topic_brief() and get_engagement_stats().")

    pdf.subsection("src/sources/ folder (one file per platform)")
    pdf.bullet("src/sources/hackernews.py - Algolia HN Search API (free, no key). Paginated search.")
    pdf.bullet(
        "src/sources/news.py - Google News RSS at news.google.com/rss/search (free, no key). "
        "Parses XML items into Post objects."
    )
    pdf.bullet(
        "src/sources/lemmy.py - lemmy.world and programming.dev /api/v3/search (free, no key)."
    )
    pdf.bullet(
        "src/sources/twitter.py - twitterapi.io or official X API v2 via tweepy (needs key)."
    )

    pdf.subsection(".streamlit/ folder")
    pdf.bullet(
        ".streamlit/config.toml - gatherUsageStats=false, toolbarMode=viewer, headless=false."
    )

    pdf.subsection(".venv/ folder")
    pdf.bullet("Virtual environment with installed packages. Created by start.bat or manually.")

    # --- 6. Every function: config.py ---
    pdf.add_page()
    pdf.section_title("6. Every Module and Function Reference")

    pdf.subsection("config.py")
    pdf.func_doc("ROOT_DIR / ENV_PATH", "Path objects pointing to project root and .env file.")
    pdf.func_doc("DEFAULT_POST_COUNT = 100", "Default number of posts to fetch in UI and CLI.")
    pdf.func_doc("MAX_POST_COUNT = 300", "Maximum slider value in Streamlit sidebar.")
    pdf.func_doc("TWITTER_BEARER_TOKEN / TWITTERAPI_IO_KEY", "Module-level strings loaded from .env at import.")
    pdf.func_doc("_is_placeholder(value)", "Returns True for empty or dummy values like changeme, xxx.")
    pdf.func_doc("sanitize_secret(value)", "Strips quotes, newlines, Bearer/Token prefixes from pasted keys.")
    pdf.func_doc("reload_env()", "Re-reads .env with override=True and refreshes module globals.")
    pdf.func_doc("get_twitter_bearer_token()", "Returns sanitized official X bearer token or empty string.")
    pdf.func_doc("get_twitterapi_io_key()", "Returns sanitized twitterapi.io key or empty string.")
    pdf.func_doc("save_env_value(key, value)", "Writes a key to .env via dotenv set_key and reloads config.")

    pdf.subsection("src/models.py")
    pdf.func_doc("Post (dataclass)", "Fields: id, text, author, source, likes, replies, created_at, url.")
    pdf.func_doc("FetchResult (dataclass)", "Fields: posts, source, credible, message, sources_used.")

    pdf.subsection("src/fetcher.py")
    pdf.func_doc("SOURCE_LABELS", "Dict mapping source keys to human-readable UI labels.")
    pdf.func_doc("available_sources()", "Returns dict of source -> bool availability (twitter needs credentials).")
    pdf.func_doc("_dedupe_posts(posts)", "Removes duplicates by first 160 chars of normalized lowercase text.")
    pdf.func_doc("_safe_fetch(label, fn, topic, count)", "Try/except wrapper; returns (label, posts) or empty list.")
    pdf.func_doc("fetch_posts(topic, count, source)", "Main orchestrator. Routes to single or parallel fetch. Returns FetchResult.")

    pdf.subsection("src/analyzer.py")
    pdf.func_doc("SentimentResult (dataclass)", "label, compound, positive, negative, neutral scores for one text.")
    pdf.func_doc("classify_sentiment(compound)", "Maps compound to positive (>=0.05), negative (<=-0.05), else neutral.")
    pdf.func_doc("_map_roberta_label(label)", "Normalizes RoBERTa LABEL_0/1/2 to negative/neutral/positive.")
    pdf.func_doc("_get_roberta_pipeline()", "Lazy-loads Hugging Face sentiment-analysis pipeline for RoBERTa model.")
    pdf.func_doc("roberta_available()", "True if transformers and torch import successfully.")
    pdf.func_doc("get_roberta_import_error()", "Returns stored error message if RoBERTa load failed.")
    pdf.func_doc("_analyze_text_vader(text)", "Runs SentimentIntensityAnalyzer.polarity_scores on text.")
    pdf.func_doc("_analyze_text_roberta(text)", "Runs pipeline on first 512 chars; compound = pos - neg.")
    pdf.func_doc("analyze_text(text, engine)", "Public single-text entry; dispatches to vader or roberta.")
    pdf.func_doc("analyze_posts(posts, engine)", "Loops all posts; returns enriched pandas DataFrame.")
    pdf.func_doc("get_sentiment_distribution(df)", "Returns percentage dict for positive, negative, neutral.")

    pdf.subsection("src/reporter.py")
    pdf.func_doc("_top_posts_by_sentiment(df, sentiment, n)", "Top n posts by absolute compound for quote examples.")
    pdf.func_doc("generate_topic_brief(topic, df, distribution, source_note)", "Builds markdown brief with table and takeaway.")
    pdf.func_doc("get_engagement_stats(df)", "Returns count, avg_likes, avg_replies per sentiment group.")

    # --- 7. Source modules ---
    pdf.add_page()
    pdf.subsection("src/sources/hackernews.py")
    pdf.func_doc("API_URL", "https://hn.algolia.com/api/v1/search")
    pdf.func_doc("_extract_text(hit)", "Combines comment_text, story_title, title, story_text from Algolia hit.")
    pdf.func_doc("fetch_posts(topic, count)", "Paginated GET loop (max 5 pages). Skips text under 15 chars. Maps points to likes.")

    pdf.subsection("src/sources/news.py")
    pdf.func_doc("API_URL", "https://news.google.com/rss/search with q, hl=en-US, gl=US, ceid=US:en.")
    pdf.func_doc("_clean_html(value)", "Strips HTML tags via regex and unescape.")
    pdf.func_doc("_post_from_item(item, index)", "Parses one RSS item to Post with gnews_ id prefix.")
    pdf.func_doc("fetch_posts(topic, count)", "GET RSS, parse channel items, return up to count posts.")

    pdf.subsection("src/sources/lemmy.py")
    pdf.func_doc("INSTANCES", "List: lemmy.world and programming.dev base URLs.")
    pdf.func_doc("_post_from_lemmy(item, source_instance, kind)", "Converts post or comment API item to Post.")
    pdf.func_doc("fetch_posts(topic, count)", "Searches Posts and Comments on each instance; local 120-char dedupe.")

    pdf.subsection("src/sources/twitter.py")
    pdf.func_doc("TwitterFetchError", "RuntimeError subclass for Twitter API failures with user-friendly messages.")
    pdf.func_doc("has_credentials()", "True if twitterapi.io key or bearer token is configured.")
    pdf.func_doc("active_provider()", "Returns twitterapi.io, official_x_api, or None (first key wins).")
    pdf.func_doc("_build_query(topic, provider)", "Builds search query with lang:en and retweet exclusion.")
    pdf.func_doc("_parse_created_at(value)", "Parses datetime from string or datetime object.")
    pdf.func_doc("_response_detail(response)", "Extracts error message from JSON or text body.")
    pdf.func_doc("_retry_after_seconds(response, attempt)", "Reads Retry-After header or exponential backoff.")
    pdf.func_doc("_twitterapi_get(headers, params)", "GET with retry on 429/5xx status codes.")
    pdf.func_doc("validate_twitterapi_io_key(api_key)", "Lightweight key validation without heavy quota use.")
    pdf.func_doc("_from_twitterapi_io(topic, count)", "Paginated advanced search with cursor; 0.35s delay between pages.")
    pdf.func_doc("_from_official_x_api(topic, count)", "tweepy Client.search_recent_tweets with pagination.")
    pdf.func_doc("fetch_posts(topic, count)", "Public entry; picks provider and returns Post list.")

    # --- 8. app.py functions ---
    pdf.add_page()
    pdf.subsection("app.py (Streamlit UI)")
    pdf.func_doc("COLORS dict", "Hex colors for positive, negative, neutral, ink, muted, surface, accent.")
    pdf.func_doc("st.set_page_config(...)", "Wide layout, expanded sidebar, page title Sentiment Analysis.")
    pdf.func_doc("Custom CSS block", "DM Sans and Instrument Serif fonts, sidebar gradient, metric cards, empty panel.")
    pdf.func_doc("Sidebar: topic, source, post_count", "Source options: all, hackernews, news, lemmy, twitter (if creds).")
    pdf.func_doc("Sidebar: sentiment_engine radio", "vader or roberta; default_engine_index=0 ensures VADER default.")
    pdf.func_doc("_sentiment_charts(distribution)", "Returns Plotly pie (donut hole=0.58) and bar figures.")
    pdf.func_doc("_sentiment_over_time_chart(df)", "Resamples by 30min/H/D; dual y-axis for % and avg compound.")
    pdf.func_doc("Analysis workflow (analyze_btn)", "fetch_posts -> analyze_posts -> brief -> metrics -> charts -> table.")
    pdf.func_doc("Empty state panel", "Shown before first run; describes HN, Google News, Lemmy, Twitter sources.")

    pdf.subsection("main.py (CLI)")
    pdf.func_doc("main()", "argparse: topic, -n count, -s source. Prints distribution and brief to stdout.")

    pdf.subsection("start.bat")
    pdf.body_text(
        "Checks Python on PATH. Creates .venv if missing. Activates venv. Compares requirements.txt "
        "timestamp to .venv/.requirements_installed.stamp and pip installs if needed. "
        "If first arg is cli, runs python main.py with remaining args. "
        "Otherwise runs: streamlit run app.py --server.port 8501 --server.address 127.0.0.1"
    )

    # --- 9. How each source works ---
    pdf.add_page()
    pdf.section_title("7. How Each Data Source Works")

    pdf.subsection("Hacker News (hackernews.py)")
    pdf.body_text(
        "Uses Algolia search at hn.algolia.com/api/v1/search. No API key. Paginates up to "
        "5 pages (100 hits per page max). _extract_text combines comment_text, story_title, title, "
        "story_text. Points become likes; num_comments becomes replies. Skips text under 15 chars. "
        "created_at from created_at_i Unix timestamp."
    )

    pdf.subsection("Google News (news.py)")
    pdf.body_text(
        "Fetches news.google.com/rss/search with q=topic, hl=en-US, gl=US, ceid=US:en. Parses RSS "
        "XML with ElementTree. _clean_html strips HTML tags from titles and descriptions. "
        "Each item becomes a Post with source=news, likes=0, replies=0, and pubDate as created_at. "
        "No API key required. Headlines often skew neutral because news writing is factual."
    )

    pdf.subsection("Lemmy (lemmy.py)")
    pdf.body_text(
        "Queries lemmy.world and programming.dev for Posts and Comments via /api/v3/search. "
        "Post titles and bodies combined. Upvotes map to likes; comment counts to replies. "
        "If one instance fails, the other still runs. Local dedupe by 120-char prefix. "
        "Replaces Reddit as a free federated forum data source."
    )

    pdf.subsection("Twitter / X (twitter.py)")
    pdf.body_text("Two providers supported. First configured key wins.")
    pdf.bullet(
        "twitterapi.io (TWITTERAPI_IO_KEY): advanced search with queryType=Latest, cursor "
        "pagination, retry on 429/5xx, 0.35s delay between pages, MAX_PAGES=15."
    )
    pdf.bullet(
        "Official X API (TWITTER_BEARER_TOKEN): tweepy Client.search_recent_tweets with "
        "bearer token from developer.x.com."
    )
    pdf.body_text(
        "Query building: multi-word topics quoted. English filter. Retweets excluded. "
        "If user already types operators (OR, AND, quotes, colon), query passed through."
    )

    # --- 10. Data models ---
    pdf.add_page()
    pdf.section_title("8. Data Models and Analyzer Output")

    pdf.subsection("Post (src/models.py)")
    pdf.bullet("id - Unique string (e.g. hn_12345, gnews_0_..., lemmy_lemmy.world_99, tweet id).")
    pdf.bullet("text - Main content analyzed by VADER or RoBERTa.")
    pdf.bullet("author - Username, news outlet name, or anonymous.")
    pdf.bullet("source - hackernews, news, lemmy, or twitter.")
    pdf.bullet("likes - Upvotes or like count (0 for Google News headlines).")
    pdf.bullet("replies - Comment or reply count.")
    pdf.bullet("created_at - Optional datetime (UTC). Required for sentiment-over-time chart.")
    pdf.bullet("url - Optional link to the original post or article.")

    pdf.subsection("FetchResult (src/models.py)")
    pdf.bullet("posts - list[Post] (may be empty on error).")
    pdf.bullet("source - Requested source key (all, hackernews, news, lemmy, twitter).")
    pdf.bullet("credible - True if real posts were found.")
    pdf.bullet("message - Human-readable status or error explanation.")
    pdf.bullet("sources_used - Display names actually used (e.g. Hacker News + Google News + Lemmy).")

    pdf.subsection("Analyzer output DataFrame columns")
    pdf.bullet("id, text, author, source, likes, replies, created_at, url (from Post)")
    pdf.bullet("sentiment - positive, negative, or neutral label")
    pdf.bullet("compound - single score from -1 to +1")
    pdf.bullet("pos_score, neg_score, neu_score - component probabilities or VADER scores")

    pdf.subsection("VADER vs RoBERTa comparison")
    pdf.bullet("VADER: instant, no download, good for short social text, uses rule lexicon + heuristics.")
    pdf.bullet("RoBERTa: slower first run (model download), GPU optional, better on Twitter-style sarcasm.")
    pdf.bullet("VADER thresholds: compound >= 0.05 positive, <= -0.05 negative.")
    pdf.bullet("RoBERTa: label = argmax of three class probabilities; compound = positive - negative.")

    # --- 11. Config ---
    pdf.section_title("9. Configuration and Environment Keys")
    pdf.subsection(".env keys")
    pdf.bullet(
        "TWITTERAPI_IO_KEY - Recommended. API key from twitterapi.io dashboard. "
        "Enables latest tweet search without official X developer approval."
    )
    pdf.bullet(
        "TWITTER_BEARER_TOKEN - Optional. Official X API v2 bearer token from developer.x.com. "
        "Used only if TWITTERAPI_IO_KEY is not set."
    )
    pdf.body_text(
        "Placeholder values (your_api_key_here, changeme, xxx) are ignored. "
        "sanitize_secret() strips quotes and paste mistakes. reload_env() refreshes keys. "
        "save_env_value() writes a key to .env."
    )

    pdf.subsection(".streamlit/config.toml")
    pdf.bullet("[browser] gatherUsageStats = false")
    pdf.bullet("[client] toolbarMode = viewer (hide Deploy toolbar)")
    pdf.bullet("[server] headless = false")

    # --- 12. How to run ---
    pdf.add_page()
    pdf.section_title("10. How to Run (Port 8501)")

    pdf.subsection("Prerequisites")
    pdf.bullet("Python 3.10 or newer.")
    pdf.bullet("Internet connection (fetches live data).")
    pdf.bullet("Optional: Twitter key in .env for X/Twitter source.")
    pdf.bullet("Optional: transformers + torch for RoBERTa (already in requirements.txt).")

    pdf.subsection("Windows quick start (start.bat)")
    pdf.code_block(
        "start.bat                    REM opens Streamlit on http://127.0.0.1:8501\n"
        "start.bat cli \"AI regulation\" -n 80 -s all"
    )

    pdf.subsection("Manual setup")
    pdf.code_block(
        "python -m venv .venv\n"
        ".venv\\Scripts\\activate\n"
        "pip install -r requirements.txt\n"
        "copy .env.example .env    REM then edit .env if using Twitter"
    )

    pdf.subsection("Streamlit dashboard (port 8501)")
    pdf.code_block(
        "streamlit run app.py --server.port 8501 --server.address 127.0.0.1\n"
        "REM or simply: start.bat"
    )
    pdf.body_text(
        "Open http://127.0.0.1:8501 (or http://localhost:8501). Enter a topic in the sidebar, "
        "choose source (all includes HN + Google News + Lemmy), set post count, pick VADER or "
        "RoBERTa engine, click Run analysis."
    )

    pdf.subsection("CLI (main.py)")
    pdf.code_block(
        "python main.py \"climate change\"\n"
        "python main.py \"python\" -n 50 -s hackernews\n"
        "python main.py \"open source\" -n 60 -s lemmy\n"
        "python main.py \"AI\" -n 40 -s twitter"
    )

    pdf.subsection("Regenerate this PDF")
    pdf.code_block(
        "pip install fpdf2\n"
        "python generate_azhar_explains.py"
    )

    # --- 13. Streamlit UI walkthrough ---
    pdf.section_title("11. Streamlit UI Walkthrough")
    pdf.body_text(
        "Before analysis: hero kicker, title, subtitle, and empty panel with four source cards."
    )
    pdf.body_text(
        "Sidebar controls: Topic text input, Source dropdown (SOURCE_LABELS formatting), "
        "Number of posts slider (20-300, default 60 for Twitter else 100), Run analysis button, "
        "Sentiment engine radio (VADER fast / Twitter-RoBERTa), Twitter connection status caption."
    )
    pdf.body_text(
        "After analysis: four metrics (Posts, Positive %, Negative %, Neutral %), "
        "Sentiment over time chart (or info message if no timestamps), "
        "Opinion mix pie + bar in left column, Brief markdown + Engagement stats in right column, "
        "Filterable posts dataframe with sentiment multiselect."
    )

    # --- 14. Viva Q&A ---
    pdf.add_page()
    pdf.section_title(f"12. Viva Questions and Short Answers ({len(VIVA_QUESTIONS)})")
    for question, answer in VIVA_QUESTIONS:
        pdf.qa_block(question, answer)

    # --- 15. Improvements ---
    pdf.add_page()
    pdf.section_title("13. Improvement Suggestions")
    pdf.bullet("Add news as a standalone CLI source choice in main.py to match Streamlit.")
    pdf.bullet("Add caching (Redis or disk) to avoid re-fetching the same topic within a window.")
    pdf.bullet("Support more sources: Mastodon, YouTube comments, Bluesky public API.")
    pdf.bullet("Add time-range filters (last 24 hours, last week) especially for Twitter.")
    pdf.bullet("Export results to CSV or PDF from the Streamlit UI.")
    pdf.bullet("Add unit tests with mocked HTTP responses for each source module.")
    pdf.bullet("Show word clouds or top keywords per sentiment using NLP tokenization.")
    pdf.bullet("Add asyncio + aiohttp as an alternative to ThreadPoolExecutor for I/O-bound fetch.")
    pdf.bullet("Improve Twitter rate-limit UX with progress bars and partial-result warnings.")
    pdf.bullet("Add user authentication if deploying publicly to protect API keys and quota.")
    pdf.bullet("Log fetch and analysis runs to SQLite for historical comparison.")
    pdf.bullet("Add language detection and multi-language sentiment models.")
    pdf.bullet("Expose RoBERTa engine selection in main.py CLI via --engine flag.")
    pdf.bullet("Batch RoBERTa inference for faster analysis on large post counts.")
    pdf.bullet("Add confidence intervals on sentiment distribution for small sample sizes.")

    pdf.ln(6)
    pdf.set_font(FONT_BODY, "I", 10)
    pdf.set_text_color(80, 80, 80)
    pdf.multi_cell(
        0,
        6,
        ascii_safe(
            "End of document. Generated by generate_azhar_explains.py (fpdf2, Helvetica, "
            "ASCII-safe) for the Twitter Sentiment Analysis project."
        ),
        align="C",
    )

    pdf.output(str(OUTPUT_PATH))
    return OUTPUT_PATH


if __name__ == "__main__":
    path = build_pdf()
    print(f"PDF created: {path}")
    print(f"File exists: {path.exists()}")
    print(f"Size: {path.stat().st_size} bytes")
