"""
extractor.py — InsightExtractor: dynamic per-user profile, Evaluator-Optimizer loop.
"""

import os
import json
import re
from langchain_anthropic import ChatAnthropic
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage

from src.analyzer.prompts import (
    build_generation_prompt,
    build_evaluator_prompt,
    build_optimizer_prompt,
)


def get_anthropic_client() -> ChatAnthropic:
    return ChatAnthropic(
        model="claude-sonnet-4-5",
        api_key=os.getenv("ANTHROPIC_API_KEY"),
        max_tokens=1500,
    )


def get_groq_client() -> ChatGroq:
    return ChatGroq(
        model="llama3-8b-8192",
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0.1,
    )


def is_paper_relevant(paper: dict, topic: str, profile: dict) -> bool:
    """Uses Groq to quickly check relevance against the user's actual profile."""
    groq = get_groq_client()
    skills = profile.get("skills", "research and technology")
    role = profile.get("current_role", "researcher")

    prompt = f"""You are a content relevance filter.

The author is a {role} with expertise in: {skills}.
Their preferred topics: {profile.get("preferred_topics", topic)}.

Paper Title: {paper['title']}
Abstract (first 300 chars): {paper['abstract'][:300]}

Is this paper relevant and interesting enough for a LinkedIn post targeting their audience?
Respond ONLY: {{"relevant": true}} or {{"relevant": false}}"""

    try:
        response = groq.invoke([HumanMessage(content=prompt)])
        result = json.loads(response.content.strip())
        return result.get("relevant", False)
    except Exception:
        return True  # Keep on parse failure


def generate_draft(paper: dict, trends_text: str, feedback_history: list[dict], profile: dict) -> dict:
    """Generates a LinkedIn post draft using the user's profile as context."""
    client = get_anthropic_client()
    prompt = build_generation_prompt(paper, trends_text, feedback_history, profile)

    response = client.invoke([HumanMessage(content=prompt)])
    raw = response.content.strip()
    raw = re.sub(r"^```json\s*|^```\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            result = json.loads(match.group())
        else:
            result = {
                "paper_title": paper["title"],
                "technical_breakthrough": "See abstract.",
                "resume_connection": "Related to the author's expertise.",
                "draft_post": raw,
            }

    usage = getattr(response, "usage_metadata", None)
    result["tokens_used"] = usage.get("total_tokens", 0) if isinstance(usage, dict) else None
    return result


def evaluate_draft(draft_post: str, paper_title: str) -> dict:
    """Scores the draft 1-10 and provides critique + suggestion."""
    client = get_anthropic_client()
    prompt = build_evaluator_prompt(draft_post, paper_title)
    response = client.invoke([HumanMessage(content=prompt)])
    raw = response.content.strip()
    raw = re.sub(r"^```json\s*|^```\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()
    try:
        return json.loads(raw)
    except Exception:
        return {"score": 7, "critique": "Could not parse evaluator.", "suggestion": "None"}


def optimize_draft(draft_post: str, critique: str, suggestion: str) -> str:
    """Rewrites the draft based on evaluator feedback."""
    client = get_anthropic_client()
    prompt = build_optimizer_prompt(draft_post, critique, suggestion)
    response = client.invoke([HumanMessage(content=prompt)])
    return response.content.strip()


def run_evaluator_optimizer(
    draft_result: dict,
    max_iterations: int = 2,
    score_threshold: int = 8,
) -> dict:
    """Evaluator-Optimizer loop: rewrites until score >= threshold."""
    draft_post = draft_result["draft_post"]
    paper_title = draft_result["paper_title"]
    score = 0

    for i in range(max_iterations):
        eval_result = evaluate_draft(draft_post, paper_title)
        score = eval_result.get("score", 0)
        print(f"[Evaluator] Round {i+1}: {score}/10 — {eval_result.get('critique', '')}")
        if score >= score_threshold:
            break
        draft_post = optimize_draft(
            draft_post,
            eval_result.get("critique", ""),
            eval_result.get("suggestion", ""),
        )

    draft_result["draft_post"] = draft_post
    draft_result["score"] = score
    return draft_result
