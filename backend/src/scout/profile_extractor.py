"""
profile_extractor.py — Extracts structured user profile context from resume PDF + LinkedIn URL.
Uses Anthropic to parse and summarize the content into a structured profile.
"""

import os
import re
import json
import requests
from io import BytesIO
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extracts raw text from a PDF file (bytes)."""
    try:
        import pdfplumber
        with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
            return "\n".join(pages).strip()
    except ImportError:
        # Fallback: pypdf
        try:
            from pypdf import PdfReader
            reader = PdfReader(BytesIO(pdf_bytes))
            return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
        except Exception as e:
            raise RuntimeError(f"Could not parse PDF: {e}")


def scrape_linkedin_text(linkedin_url: str) -> str:
    """
    Attempts a lightweight scrape of a public LinkedIn profile.
    NOTE: LinkedIn aggressively blocks scraping. This returns a best-effort result.
    For production use, the user should paste their LinkedIn 'About' section manually.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }
    try:
        resp = requests.get(linkedin_url, headers=headers, timeout=10)
        # Strip HTML
        text = re.sub(r"<[^>]+>", " ", resp.text)
        text = re.sub(r"\s+", " ", text).strip()
        # Return up to 3000 chars of meaningful content
        return text[:3000]
    except Exception as e:
        return f"[Could not scrape LinkedIn: {e}. User should paste their About section manually.]"


def build_profile_from_resume(resume_text: str, linkedin_text: str = "") -> dict:
    """
    Uses Anthropic Claude to extract structured profile data from resume text.
    Returns a dict matching UserProfile fields.
    """
    client = ChatAnthropic(
        model="claude-sonnet-4-5",
        api_key=os.getenv("ANTHROPIC_API_KEY"),
        max_tokens=1200,
    )

    prompt = f"""You are a profile analyzer for a content generation platform.

A user has uploaded their resume and optionally their LinkedIn profile. Extract a structured profile from this data.

Resume Text:
---
{resume_text[:4000]}
---

LinkedIn Text (may be incomplete or empty):
---
{linkedin_text[:2000] if linkedin_text else "Not provided."}
---

Return ONLY a JSON object with these exact fields:
{{
  "profile_summary": "2-3 sentence summary of who they are and their main expertise area.",
  "current_role": "Their most recent job title.",
  "current_company": "Their most recent employer.",
  "skills": "Comma-separated list of 10-15 key technical skills.",
  "key_experiences": "JSON array of up to 4 past roles. Each: {{\\\"role\\\": \\\"...\\\", \\\"company\\\": \\\"...\\\", \\\"key_achievement\\\": \\\"One sentence describing something specific they built or accomplished.\\\"}}"
  "preferred_topics": "Comma-separated list of 3-5 research/industry topics most relevant to their work."
}}

Be specific. Use their actual achievements, tools, and terminology from the text.
"""

    response = client.invoke([HumanMessage(content=prompt)])
    raw = response.content.strip()
    raw = re.sub(r"^```json\s*|^```\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()

    try:
        result = json.loads(raw)
        # Ensure key_experiences is stored as a JSON string for SQLite
        if isinstance(result.get("key_experiences"), list):
            result["key_experiences"] = json.dumps(result["key_experiences"])
        return result
    except Exception:
        return {
            "profile_summary": "Could not parse profile. Please update manually.",
            "current_role": "",
            "current_company": "",
            "skills": "",
            "key_experiences": "[]",
            "preferred_topics": "",
        }
