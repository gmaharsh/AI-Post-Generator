"""
bio_query.py — PaperScout: Fetches papers from PubMed & bioRxiv.
Supports dynamic topic queries and the user input queue.
"""

import os
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Optional

from Bio import Entrez

Entrez.email = os.getenv("ENTREZ_EMAIL", "mrunali@example.com")

# ─── PubMed ──────────────────────────────────────────────────────────────────

def fetch_pubmed_papers(topic: str, days_back: int = 7, max_results: int = 5) -> list[dict]:
    """
    Searches PubMed for recent papers on a given topic.
    Returns a list of paper dicts with id, title, abstract, source.
    """
    since_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y/%m/%d")
    query = f'({topic}[Title/Abstract]) AND ("{since_date}"[Date - Publication] : "3000"[Date - Publication])'

    handle = Entrez.esearch(db="pubmed", term=query, retmax=max_results, sort="relevance")
    record = Entrez.read(handle)
    handle.close()

    ids = record.get("IdList", [])
    if not ids:
        return []

    handle = Entrez.efetch(db="pubmed", id=",".join(ids), rettype="xml", retmode="xml")
    raw_xml = handle.read()
    handle.close()

    return _parse_pubmed_xml(raw_xml)


def _parse_pubmed_xml(raw_xml: bytes) -> list[dict]:
    root = ET.fromstring(raw_xml)
    papers = []
    for article in root.findall(".//PubmedArticle"):
        try:
            pmid = article.findtext(".//PMID", "")
            title = article.findtext(".//ArticleTitle", "No title")
            abstract_parts = article.findall(".//AbstractText")
            abstract = " ".join(p.text or "" for p in abstract_parts if p.text)
            journal = article.findtext(".//Journal/Title", "Unknown Journal")
            pub_date_year = article.findtext(".//PubDate/Year", "")
            pub_date_month = article.findtext(".//PubDate/Month", "")
            authors_nodes = article.findall(".//Author")
            authors = []
            for a in authors_nodes[:3]:
                lname = a.findtext("LastName", "")
                fname = a.findtext("ForeName", "")
                if lname:
                    authors.append(f"{fname} {lname}".strip())
            papers.append({
                "id": f"pubmed_{pmid}",
                "raw_id": pmid,
                "title": title.strip(),
                "abstract": abstract.strip(),
                "journal": journal,
                "authors": authors,
                "pub_date": f"{pub_date_month} {pub_date_year}".strip(),
                "source": "pubmed",
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            })
        except Exception:
            continue
    return papers


# ─── bioRxiv ─────────────────────────────────────────────────────────────────

def fetch_biorxiv_papers(topic: str, days_back: int = 7, max_results: int = 5) -> list[dict]:
    """
    Searches bioRxiv for recent preprints matching a topic via the REST API.
    Returns a list of paper dicts.
    """
    since = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    today = datetime.now().strftime("%Y-%m-%d")
    url = f"https://api.biorxiv.org/details/biorxiv/{since}/{today}/0/json"

    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[bioRxiv] API error: {e}")
        return []

    papers = []
    topic_lower = topic.lower()
    for item in data.get("collection", []):
        if len(papers) >= max_results:
            break
        combined = (item.get("title", "") + " " + item.get("abstract", "")).lower()
        if any(kw in combined for kw in topic_lower.split()):
            doi = item.get("doi", "")
            papers.append({
                "id": f"biorxiv_{doi.replace('/', '_')}",
                "raw_id": doi,
                "title": item.get("title", "").strip(),
                "abstract": item.get("abstract", "").strip(),
                "journal": "bioRxiv (Preprint)",
                "authors": item.get("authors", "").split(";")[:3],
                "pub_date": item.get("date", ""),
                "source": "biorxiv",
                "url": f"https://www.biorxiv.org/content/{doi}",
            })
    return papers


# ─── arXiv ───────────────────────────────────────────────────────────────────

def fetch_arxiv_papers(topic: str, days_back: int = 7, max_results: int = 5) -> list[dict]:
    """
    Searches arXiv via the public Atom API for recent papers on a topic.
    Good for: cs.AI, cs.LG, q-bio (quantitative biology), stat.ML.
    arXiv covers cross-disciplinary AI + biology work that bioRxiv misses.
    """
    import urllib.parse
    from datetime import timezone

    # arXiv search query: use all: for full-text search across title+abstract
    query = urllib.parse.quote(f"all:{topic}")
    url = (
        f"https://export.arxiv.org/api/query"
        f"?search_query={query}"
        f"&sortBy=submittedDate&sortOrder=descending"
        f"&max_results={max_results}"
    )

    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
    except Exception as e:
        print(f"[arXiv] API error: {e}")
        return []

    try:
        root = ET.fromstring(resp.content)
    except Exception as e:
        print(f"[arXiv] XML parse error: {e}")
        return []

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
    papers = []

    for entry in root.findall("atom:entry", ns):
        try:
            published_str = entry.findtext("atom:published", "", ns)
            if published_str:
                pub_dt = datetime.fromisoformat(published_str.replace("Z", "+00:00"))
                if pub_dt < cutoff:
                    continue

            arxiv_id = (entry.findtext("atom:id", "", ns) or "").split("/abs/")[-1]
            title = (entry.findtext("atom:title", "", ns) or "").replace("\n", " ").strip()
            summary = (entry.findtext("atom:summary", "", ns) or "").replace("\n", " ").strip()
            authors = [
                a.findtext("atom:name", "", ns)
                for a in entry.findall("atom:author", ns)
            ]

            papers.append({
                "id": f"arxiv_{arxiv_id.replace('/', '_')}",
                "raw_id": arxiv_id,
                "title": title,
                "abstract": summary,
                "journal": "arXiv (Preprint)",
                "authors": authors[:3],
                "pub_date": published_str[:10] if published_str else "",
                "source": "arxiv",
                "url": f"https://arxiv.org/abs/{arxiv_id}",
            })
        except Exception:
            continue

    return papers


# ─── Combined Fetch ──────────────────────────────────────────────────────────

def fetch_papers(topic: str, days_back: int = 7) -> list[dict]:
    """
    Main entrypoint: fetches from PubMed, bioRxiv, AND arXiv.
    - PubMed: peer-reviewed biology/medicine
    - bioRxiv: biology preprints
    - arXiv: CS/AI/ML + quantitative biology (q-bio) — catches cross-disciplinary work
    """
    pubmed = fetch_pubmed_papers(topic, days_back=days_back, max_results=5)
    biorxiv = fetch_biorxiv_papers(topic, days_back=days_back, max_results=4)
    arxiv = fetch_arxiv_papers(topic, days_back=days_back, max_results=4)
    return pubmed + biorxiv + arxiv
