"""
web_search.py — Real-time web search for Luna AI (v2 — Deep Search)

Now actually fetches and reads content from search result pages,
not just titles/snippets. This gives the LLM real data to work with.

Uses DuckDuckGo (free, no API key needed) + requests for page scraping.
"""

import re
import requests
from html import unescape

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

# Keywords that signal the user wants LIVE / REAL-TIME information
_REALTIME_PATTERNS = [
    # Sports
    r'\b(score|scores|scoreboard|match|ipl|cricket|football|soccer|nba|nfl)\b',
    r'\b(who won|who is winning|who\'s winning|result of|results of)\b',
    r'\b(t20|odi|test match|world cup|champions league|premier league)\b',
    r'\b(rcb|csk|mi|kkr|srh|dc|pbks|rr|gt|lsg)\b',  # IPL teams
    # Finance
    r'\b(stock|share price|price of|bitcoin|crypto|sensex|nifty|market)\b',
    # Current events
    r'\b(latest|current|today|right now|live|breaking|happening)\b',
    r'\b(election|president|prime minister|who is the)\b',
    r'\b(trending|viral|top stories)\b',
    # Explicit search requests
    r'\b(search for|look up|find out|google|check online)\b',
]

_COMPILED = [re.compile(p, re.IGNORECASE) for p in _REALTIME_PATTERNS]


def needs_realtime_search(query: str) -> bool:
    """Check if a query needs live web data to answer properly."""
    q = query.lower()
    if re.match(r'^(open|play|close|stop|set|turn|increase|decrease|mute|pause|resume)', q):
        return False
    return any(p.search(q) for p in _COMPILED)


def _extract_text_from_html(html: str, max_chars: int = 1500) -> str:
    """Extract readable text from HTML, stripping all tags and scripts."""
    # Remove script, style, nav, footer, header tags and their content
    for tag in ['script', 'style', 'nav', 'footer', 'header', 'aside', 'noscript']:
        html = re.sub(rf'<{tag}[^>]*>.*?</{tag}>', '', html, flags=re.DOTALL | re.IGNORECASE)
    # Remove all HTML tags
    text = re.sub(r'<[^>]+>', ' ', html)
    # Decode HTML entities
    text = unescape(text)
    # Clean whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    # Remove very short lines (usually navigation junk)
    lines = text.split('.')
    useful = [l.strip() for l in lines if len(l.strip()) > 30]
    text = '. '.join(useful)
    return text[:max_chars]


def _fetch_page_content(url: str, timeout: float = 2.0) -> str:
    """Fetch and extract text content from a URL."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36'
        }
        resp = requests.get(url, headers=headers, timeout=timeout)
        if resp.status_code == 200:
            return _extract_text_from_html(resp.text)
    except Exception as e:
        print(f"[WebSearch] fetch error for {url}: {e}")
    return ""


def web_search(query: str, max_results: int = 5) -> str:
    """
    Search the web and return rich content from actual pages.
    1. Gets search results from DuckDuckGo (titles + snippets)
    2. Fetches actual page content from top 2 results
    3. Combines everything into a detailed context block
    """
    try:
        with DDGS() as ddgs:
            # Get text search results
            text_results = list(ddgs.text(query, max_results=max_results))

            # Also try news results for fresher data
            try:
                news_results = list(ddgs.news(query, max_results=2))
            except Exception:
                news_results = []

        if not text_results and not news_results:
            return ""

        lines = []

        # Add news results first (they're usually more current)
        if news_results:
            lines.append("--- LATEST NEWS ---")
            for i, r in enumerate(news_results, 1):
                title = r.get("title", "")
                body = r.get("body", "")
                date = r.get("date", "")
                source = r.get("source", "")
                lines.append(f"News {i}: [{source} {date}] {title}. {body}")

        # Add search result snippets
        lines.append("--- SEARCH RESULTS ---")
        for i, r in enumerate(text_results, 1):
            title = r.get("title", "")
            body = r.get("body", "")
            lines.append(f"Result {i}: {title} — {body}")

        # Fetch actual page content from top 2 results for deeper data
        pages_fetched = 0
        for r in text_results[:3]:
            url = r.get("href", "")
            if not url or pages_fetched >= 1:
                continue
            # Skip certain domains that block scraping
            if any(d in url for d in ['youtube.com', 'twitter.com', 'x.com', 
                                       'facebook.com', 'instagram.com', 'reddit.com']):
                continue
            content = _fetch_page_content(url)
            if content and len(content) > 100:
                lines.append(f"--- PAGE CONTENT from {r.get('title', url)[:50]} ---")
                lines.append(content)
                pages_fetched += 1

        return "\n".join(lines)

    except Exception as e:
        print(f"[WebSearch] error: {e}")
        return ""


def search_for_prompt(query: str) -> str | None:
    """
    If the query needs real-time info, search and return a context block.
    Returns None if no search is needed.
    """
    if not needs_realtime_search(query):
        return None

    print(f"[WebSearch] Deep searching: {query}")
    results = web_search(query)
    if not results:
        return None

    return results

def get_first_search_link(query: str) -> str | None:
    """Search DuckDuckGo and return the URL of the very first search result."""
    try:
        try:
            from ddgs import DDGS
        except ImportError:
            from duckduckgo_search import DDGS
        
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=3))
            if results:
                for r in results:
                    url = r.get("href")
                    if url and not any(d in url for d in ['youtube.com/embed', 'facebook.com/login']):
                        return url
    except Exception as e:
        print(f"[WebSearch] Link search error for {query}: {e}")
    return None
