"""
graph.py — Multi-tenant LangGraph Workflow.
All nodes are now user-scoped (user_id + user profile).
"""

import operator
from typing import Annotated, TypedDict, Optional, Any

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from src.scout.bio_query import fetch_papers
from src.scout.trends import fetch_linkedin_trends, format_trends_for_prompt
from src.analyzer.extractor import is_paper_relevant, generate_draft, run_evaluator_optimizer
from src.memory.tracker import (
    init_db,
    is_paper_processed,
    mark_paper_processed,
    save_generated_post,
    get_recent_user_feedback,
    get_pending_user_queue,
    mark_queue_item_processed,
    get_user_profile,
)
from src.publisher.notifier import notify


# ─── State ────────────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    user_id: int
    user_email: str
    user_name: str
    topic: str
    profile: dict
    raw_papers: list[dict]
    trends: list[dict]
    trends_text: str
    filtered_papers: list[dict]
    feedback_history: list[dict]
    generated_posts: Annotated[list[dict], operator.add]
    post_ids: Annotated[list[int], operator.add]
    token_usage: Annotated[list[int], operator.add]
    errors: Annotated[list[str], operator.add]


# ─── Nodes ────────────────────────────────────────────────────────────────────

def node_fetch_papers(state: AgentState) -> dict:
    print(f"[PaperScout] Fetching for user {state['user_id']} | topic: {state['topic']}")
    papers = fetch_papers(state["topic"], days_back=7)

    queue_items = get_pending_user_queue(state["user_id"])
    for item in queue_items:
        extra = fetch_papers(item.topic_or_url, days_back=30)
        papers.extend(extra)
        mark_queue_item_processed(item.id)
        print(f"[PaperScout] User queue item: {item.topic_or_url}")

    print(f"[PaperScout] Found {len(papers)} candidate paper(s).")
    return {"raw_papers": papers}


def node_fetch_trends(state: AgentState) -> dict:
    print(f"[TrendScout] Fetching trends for: {state['topic']}")
    trends = fetch_linkedin_trends(state["topic"])
    trends_text = format_trends_for_prompt(trends)
    return {"trends": trends, "trends_text": trends_text}


def node_filter_papers(state: AgentState) -> dict:
    print("[Filter] Filtering papers with Groq...")
    profile = state.get("profile", {})
    filtered = []
    for paper in state["raw_papers"]:
        if is_paper_processed(state["user_id"], paper["id"]):
            continue
        if is_paper_relevant(paper, state["topic"], profile):
            filtered.append(paper)
    filtered = filtered[:3]
    feedback_history = get_recent_user_feedback(state["user_id"], limit=5)
    print(f"[Filter] {len(filtered)} papers passed.")
    return {"filtered_papers": filtered, "feedback_history": feedback_history}


def node_generate_and_evaluate(state: AgentState) -> dict:
    posts, post_ids, token_total = [], [], []
    profile = state.get("profile", {})

    for paper in state["filtered_papers"]:
        print(f"\n[InsightExtractor] Processing: {paper['title'][:60]}")
        try:
            draft_result = generate_draft(paper, state["trends_text"], state["feedback_history"], profile)
            final_result = run_evaluator_optimizer(draft_result, max_iterations=2, score_threshold=8)

            post_id = save_generated_post(state["user_id"], {
                "paper_id": paper["id"],
                "paper_title": final_result["paper_title"],
                "technical_breakthrough": final_result["technical_breakthrough"],
                "resume_connection": final_result["resume_connection"],
                "draft_post": final_result["draft_post"],
                "score": final_result.get("score"),
                "tokens_used": final_result.get("tokens_used"),
            })

            mark_paper_processed(state["user_id"], paper["id"], paper["title"], paper["source"])
            notify(final_result, post_id, state["user_email"], state["user_name"])

            posts.append(final_result)
            post_ids.append(post_id)
            if final_result.get("tokens_used"):
                token_total.append(final_result["tokens_used"])

            print(f"[InsightExtractor] ✅ Post #{post_id} done. Score: {final_result.get('score')}/10")

        except Exception as e:
            msg = f"Error on paper {paper['id']}: {e}"
            print(f"[InsightExtractor] ❌ {msg}")
            return {"errors": [msg]}

    return {"generated_posts": posts, "post_ids": post_ids, "token_usage": token_total}


# ─── Graph Build ─────────────────────────────────────────────────────────────

def build_graph(db_path: str = "data/memory.sqlite3") -> Any:
    import os
    os.makedirs("data", exist_ok=True)

    builder = StateGraph(AgentState)
    builder.add_node("fetch_papers", node_fetch_papers)
    builder.add_node("fetch_trends", node_fetch_trends)
    builder.add_node("filter_papers", node_filter_papers)
    builder.add_node("generate_and_evaluate", node_generate_and_evaluate)

    # Parallel: both fetch_papers and fetch_trends start from START
    builder.add_edge(START, "fetch_papers")
    builder.add_edge(START, "fetch_trends")
    builder.add_edge("fetch_papers", "filter_papers")
    builder.add_edge("fetch_trends", "filter_papers")
    builder.add_edge("filter_papers", "generate_and_evaluate")
    builder.add_edge("generate_and_evaluate", END)

    memory = MemorySaver()
    return builder.compile(checkpointer=memory)


def run_workflow(
    user_id: int,
    user_email: str,
    user_name: str,
    topic: str,
    thread_id: str = "default",
) -> AgentState:
    init_db()
    graph = build_graph()
    config = {"configurable": {"thread_id": f"user_{user_id}_{thread_id}"}}

    # Load profile for this user
    db_profile = get_user_profile(user_id)
    profile = {}
    if db_profile:
        profile = {
            "profile_summary": db_profile.profile_summary,
            "current_role": db_profile.current_role,
            "current_company": db_profile.current_company,
            "skills": db_profile.skills,
            "key_experiences": db_profile.key_experiences,
            "preferred_topics": db_profile.preferred_topics,
        }

    initial_state: AgentState = {
        "user_id": user_id,
        "user_email": user_email,
        "user_name": user_name,
        "topic": topic or profile.get("preferred_topics", "Bioinformatics OR Genomics"),
        "profile": profile,
        "raw_papers": [],
        "trends": [],
        "trends_text": "",
        "filtered_papers": [],
        "feedback_history": [],
        "generated_posts": [],
        "post_ids": [],
        "token_usage": [],
        "errors": [],
    }

    print(f"\n{'='*60}\n  PostIQ Agent | User: {user_name} | Topic: {topic}\n{'='*60}\n")
    result = graph.invoke(initial_state, config=config)

    print(f"\n  ✅ Done | Posts: {len(result.get('generated_posts',[]))} | Tokens: {sum(result.get('token_usage',[]))}")
    return result
