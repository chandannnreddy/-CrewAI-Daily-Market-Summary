import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API Keys
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# LLM Configuration (Gemini-only)
LLM_PROVIDER = "gemini"
LLM_MODEL = os.getenv("MODEL", "gemini/gemini-1.5-flash")

# Configure Gemini API key for downstream libraries (e.g., LiteLLM)
os.environ["GEMINI_API_KEY"] = GEMINI_API_KEY

# Application Settings
MARKET_TIMEZONE = os.getenv("MARKET_TIMEZONE", "US/Eastern")
TARGET_LANGUAGES = os.getenv("TARGET_LANGUAGES", "hi,ar,he").split(",")
MAX_NEWS_ITEMS = int(os.getenv("MAX_NEWS_ITEMS", "5"))
PDF_OUTPUT_DIR = os.getenv("PDF_OUTPUT_DIR", "reports")

def validate_required_env() -> None:
    """Validate required environment variables at runtime, not import time."""
    missing = []
    for var in ["TAVILY_API_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "GEMINI_API_KEY"]:
        if not os.getenv(var):
            missing.append(var)
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")
