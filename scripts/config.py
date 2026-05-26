import os

# --- API Keys (set via environment variables) ---
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
PRODUCT_HUNT_TOKEN = os.getenv("PRODUCT_HUNT_TOKEN", "")

# --- Collector settings ---
COLLECTOR_TIMEOUT = 30  # seconds per HTTP request
COLLECTOR_RETRIES = 2
COLLECTOR_RETRY_DELAY = 3  # seconds

# --- GitHub collector ---
GITHUB_TOPICS = ["ai"]
GITHUB_LOOKBACK_DAYS = 7
GITHUB_MIN_STARS = 50

# --- Model updates collector ---
HF_API_URL = "https://huggingface.co/api/models"
HF_MODELS_LIMIT = 30
HF_MIN_DOWNLOADS = 10
HF_MIN_LIKES = 0
RSS_FEEDS_MODELS = [
    "https://openai.com/blog/rss.xml",
    "https://www.anthropic.com/blog/rss.xml",
    "https://blog.google/technology/ai/rss/",
    "https://ai.meta.com/blog/feed/",
    "https://deepmind.google/blog/feed/",
]

# --- AI tools collector ---
PH_API_URL = "https://api.producthunt.com/v2/api/graphql"
RSS_FEEDS_TOOLS = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://venturebeat.com/category/ai/feed/",
]

# --- Leaderboard collector ---
LEADERBOARD_HISTORY_FILE = "data/leaderboard_history.json"
ARENA_AI_API_URL = "https://api.wulong.dev/arena-ai-leaderboards/v1"
ARENA_LEADERBOARDS = ["text", "code", "vision"]

# --- Thought leaders / AI opinions collector ---
# Topic queries that find articles where influential people share views on AI.
# No hardcoded name lists — AI curation during report generation decides who matters.
OPINION_SEARCH_QUERIES = [
    'AI CEO says future',
    'AI founder predicts',
    'AI executive warns',
    'AI leader interview',
    'AI opinion business',
    'AI keynote speech',
    'AI industry leader',
    'AI chief explains',
    'AI investor outlook',
    'AI scientist argues',
    'AI future technology leader',
    'AI transformation business',
    'AI board chairman',
    'AI co-founder vision',
    'AI entrepreneur discusses',
    'AI professor research',
    'AI regulator warns',
    'AI policy government',
]

# Words that indicate a direct quote or personal viewpoint (stronger signal)
QUOTE_INDICATORS = [
    "said", "says", "according to", "told", "wrote", "explained",
    "argued", "believes", "thinks", "predicts", "warned",
    "interview", "op-ed", "essay", "keynote", "speech",
    "announced his", "announced her", "shared his", "shared her",
    "认为", "表示", "指出", "预测",
]

# Must-mention baseline for relevance
AI_TERMS = ["AI", "artificial intelligence", "AGI", "LLM", "large language",
            "machine learning", "deep learning", "GPT", "Claude", "Gemini",
            "OpenAI", "Anthropic", "DeepMind", "transformer"]

# Position/seniority indicators (helps AI identify influential voices)
ROLE_INDICATORS = [
    "CEO", "CTO", "founder", "co-founder", "executive", "chairman",
    "chief", "president", "partner", "director", "scientist",
    "professor", "investor", "billionaire",
]

# Google News RSS base URL
GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"

# RSS feeds with strong AI opinion/interview coverage
RSS_FEEDS_OPINIONS = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://venturebeat.com/category/ai/feed/",
    "https://www.theverge.com/ai-artificial-intelligence/rss/index.xml",
    "https://feeds.bloomberg.com/technology/news.rss",
    "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664",
    "https://www.wired.com/feed/tag/ai/latest/rss",
    "https://arstechnica.com/ai/feed/",
]

# Max raw items collected (AI curates down to final selection)
MAX_OPINION_ITEMS = 30
