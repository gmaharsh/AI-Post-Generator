"""
trends.py — TrendScout: Fetches real-time bioinformatics/genomics trends.
Uses SerpAPI to search LinkedIn + Google for what's trending in the field.
Avoids generic content by focusing on technical, niche bioinformatics discussions.
"""

import os
from serpapi import GoogleSearch

SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY", "")


def fetch_linkedin_trends(topic: str, num_results: int = 5) -> list[dict]:
    """
    Searches LinkedIn-focused queries via SerpAPI Google Search.
    Returns a list of trend snippets with title, snippet, and URL.
    Gracefully returns empty list if no API key is set.
    """
    if not SERPAPI_API_KEY:
        print("[TrendScout] No SERPAPI_API_KEY set — skipping trends.")
        return []

    queries = [
        f'site:linkedin.com/posts "{topic}" bioinformatics',
        f'"{topic}" bioinformatics breakthrough 2025 site:linkedin.com OR site:nature.com OR site:biorxiv.org',
    ]

    trends = []
    for query in queries:
        try:
            params = {
                "q": query,
                "api_key": SERPAPI_API_KEY,
                "num": str(num_results),
                "hl": "en",
                "gl": "us",
            }
            results = GoogleSearch(params).get_dict()
            for r in results.get("organic_results", []):
                trends.append({
                    "title": r.get("title", ""),
                    "snippet": r.get("snippet", ""),
                    "url": r.get("link", ""),
                    "source": "linkedin_trend",
                })
        except Exception as e:
            print(f"[TrendScout] SerpAPI error: {e}")

    # Deduplicate by title
    seen, unique = set(), []
    for t in trends:
        if t["title"] not in seen:
            seen.add(t["title"])
            unique.append(t)

    return unique[:num_results]


def format_trends_for_prompt(trends: list[dict]) -> str:
    """Formats trends into a clean text block for injection into LLM prompts."""
    if not trends:
        return "No specific LinkedIn trends found today."
    lines = []
    for i, t in enumerate(trends, 1):
        lines.append(f"{i}. [{t['title']}] — {t['snippet']}\n   URL: {t['url']}")
    return "\n\n".join(lines)
