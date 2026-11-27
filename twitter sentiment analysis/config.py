# --- PART: Paths and environment loading ---
import os
import re
from pathlib import Path

from dotenv import load_dotenv, set_key

ROOT_DIR = Path(__file__).parent
ENV_PATH = ROOT_DIR / ".env"

load_dotenv(ENV_PATH)

# --- PART: Default fetch limits ---
DEFAULT_POST_COUNT = 100
MAX_POST_COUNT = 300

# --- PART: Twitter / X credential variables (loaded from .env) ---
# Official X API (developer.x.com) -- pay-per-use for most new accounts
TWITTER_BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN", "").strip()

# Practical latest-posts provider (twitterapi.io) -- free trial credits
TWITTERAPI_IO_KEY = os.getenv("TWITTERAPI_IO_KEY", "").strip()


# --- PART: Placeholder detection (ignore dummy values in .env) ---
def _is_placeholder(value: str) -> bool:
  if not value:
    return True
  lowered = value.lower()
  return lowered in {
    "your_bearer_token_here",
    "your_api_key_here",
    "changeme",
    "xxx",
  }


# --- PART: Secret sanitization (clean pasted API keys) ---
def sanitize_secret(value: str) -> str:
  """Normalize pasted secrets from dashboards / password managers."""
  if value is None:
    return ""
  text = str(value).strip()
  # Strip wrapping quotes added by editors or dotenv set_key round-trips
  if len(text) >= 2 and text[0] == text[-1] and text[0] in {"'", '"'}:
    text = text[1:-1].strip()
  # Common paste mistakes
  text = text.replace("\r", "").replace("\n", "").replace("\t", "").strip()
  text = re.sub(r"^(Bearer|Token|Api[_-]?Key)\s+", "", text, flags=re.IGNORECASE)
  return text.strip()


# --- PART: Reload .env and expose credential getters ---
def reload_env() -> None:
  """Reload credentials from .env into process env + module globals."""
  global TWITTER_BEARER_TOKEN, TWITTERAPI_IO_KEY
  load_dotenv(ENV_PATH, override=True)
  TWITTER_BEARER_TOKEN = sanitize_secret(os.getenv("TWITTER_BEARER_TOKEN", ""))
  TWITTERAPI_IO_KEY = sanitize_secret(os.getenv("TWITTERAPI_IO_KEY", ""))


def get_twitter_bearer_token() -> str:
  reload_env()
  token = sanitize_secret(TWITTER_BEARER_TOKEN)
  return "" if _is_placeholder(token) else token


def get_twitterapi_io_key() -> str:
  reload_env()
  key = sanitize_secret(TWITTERAPI_IO_KEY)
  return "" if _is_placeholder(key) else key


# --- PART: Save a key to .env and refresh in-memory config ---
def save_env_value(key: str, value: str) -> str:
  """Create/update a key in .env and refresh in-memory config. Returns cleaned value."""
  cleaned = sanitize_secret(value)
  ENV_PATH.touch(exist_ok=True)
  # Write without extra quoting surprises: set_key quotes; sanitize on read handles it.
  set_key(str(ENV_PATH), key, cleaned, quote_mode="never")
  os.environ[key] = cleaned
  reload_env()
  return cleaned
