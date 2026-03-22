"""
main.py — FastAPI Backend for PostIQ (multi-tenant platform).
Handles: Google OAuth token verification, user onboarding (resume upload),
         per-user LangGraph runs, post history, feedback, and queuing.
"""

import os
import json
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Form, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import requests as http_requests

load_dotenv()

from src.memory.tracker import (
    init_db,
    upsert_user,
    get_user_by_google_id,
    save_user_profile,
    get_user_profile,
    get_recent_posts,
    update_user_feedback,
    add_to_queue,
)
from src.scout.profile_extractor import (
    extract_text_from_pdf,
    scrape_linkedin_text,
    build_profile_from_resume,
)
from src.graph import run_workflow

# ─── App Setup ────────────────────────────────────────────────────────────────

app = FastAPI(title="PostIQ — AI LinkedIn Content Platform", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_URL", "http://localhost:3000")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


# ─── Auth Helper ──────────────────────────────────────────────────────────────

def verify_google_token(authorization: str = Header(...)):
    """
    Verifies a Google OAuth access token by calling the Google userinfo endpoint.
    Returns the user's Google profile dict.
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header.")
    token = authorization.split(" ", 1)[1]
    resp = http_requests.get(GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {token}"})
    if resp.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid or expired Google token.")
    return resp.json()


def get_current_user(google_info: dict = Depends(verify_google_token)):
    """Upserts and returns the platform user, derived from the verified Google token."""
    user = upsert_user(
        google_id=google_info["sub"],
        email=google_info["email"],
        name=google_info.get("name", ""),
        picture=google_info.get("picture", ""),
    )
    return user


# ─── Request Models ───────────────────────────────────────────────────────────

class RunRequest(BaseModel):
    topic: str = ""
    thread_id: str = "daily"


class FeedbackRequest(BaseModel):
    score: int
    feedback_text: str


class QueueRequest(BaseModel):
    topic_or_url: str
    notes: str = ""


class LinkedInRequest(BaseModel):
    linkedin_url: str


# ─── Routes ──────────────────────────────────────────────────────────────────

@app.get("/health")
def health_check():
    return {"status": "ok", "platform": "PostIQ"}


@app.get("/me")
def get_me(user=Depends(get_current_user)):
    """Returns the current authenticated user's info and profile completion status."""
    profile = get_user_profile(user.id)
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "picture": user.picture,
        "profile_complete": profile is not None and bool(profile.profile_summary),
        "profile": {
            "profile_summary": profile.profile_summary if profile else None,
            "current_role": profile.current_role if profile else None,
            "current_company": profile.current_company if profile else None,
            "skills": profile.skills if profile else None,
            "preferred_topics": profile.preferred_topics if profile else None,
        } if profile else None,
    }


@app.post("/onboard/resume")
async def upload_resume(
    file: UploadFile = File(...),
    linkedin_url: str = Form(default=""),
    user=Depends(get_current_user),
):
    """
    Accepts a resume PDF upload + optional LinkedIn URL.
    Extracts text, scrapes LinkedIn (best effort), and builds a structured profile via LLM.
    """
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF resumes are supported.")

    pdf_bytes = await file.read()
    if len(pdf_bytes) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Resume must be under 5MB.")

    try:
        resume_text = extract_text_from_pdf(pdf_bytes)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Could not parse PDF: {e}")

    linkedin_text = ""
    if linkedin_url:
        linkedin_text = scrape_linkedin_text(linkedin_url)

    profile_data = build_profile_from_resume(resume_text, linkedin_text)
    profile_data["resume_raw_text"] = resume_text[:8000]
    profile_data["linkedin_url"] = linkedin_url

    save_user_profile(user.id, profile_data)
    return {"success": True, "profile": profile_data}


@app.post("/run")
def trigger_run(req: RunRequest, user=Depends(get_current_user)):
    """Triggers the LangGraph agent workflow for the current user."""
    profile = get_user_profile(user.id)
    if not profile:
        raise HTTPException(
            status_code=400,
            detail="Please complete onboarding (upload resume) before running the agent."
        )

    topic = req.topic or profile.preferred_topics or "Bioinformatics OR Genomics OR AI in Healthcare"

    try:
        result = run_workflow(
            user_id=user.id,
            user_email=user.email,
            user_name=user.name,
            topic=topic,
            thread_id=req.thread_id,
        )
        return {
            "success": True,
            "posts_generated": len(result.get("generated_posts", [])),
            "post_ids": result.get("post_ids", []),
            "total_tokens": sum(result.get("token_usage", [])),
            "errors": result.get("errors", []),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/posts")
def get_posts(days: int = 30, user=Depends(get_current_user)):
    """Returns recent generated posts for the current user."""
    posts = get_recent_posts(user.id, days=days)
    return [
        {
            "id": p.id,
            "paper_title": p.paper_title,
            "technical_breakthrough": p.technical_breakthrough,
            "resume_connection": p.resume_connection,
            "draft_post": p.draft_post,
            "score": p.score,
            "user_score": p.user_score,
            "user_feedback_text": p.user_feedback_text,
            "tokens_used": p.tokens_used,
            "created_at": p.created_at.isoformat(),
        }
        for p in posts
    ]


@app.post("/feedback/{post_id}")
def submit_feedback(post_id: int, req: FeedbackRequest, user=Depends(get_current_user)):
    """Saves the user's 1–10 score and text feedback. Improves next generation."""
    if not 1 <= req.score <= 10:
        raise HTTPException(status_code=400, detail="Score must be between 1 and 10.")
    update_user_feedback(post_id, user.id, req.score, req.feedback_text)
    return {"success": True}


@app.post("/queue")
def add_queue_item(req: QueueRequest, user=Depends(get_current_user)):
    """Adds a topic or paper URL to be covered in the next agent run."""
    add_to_queue(user.id, req.topic_or_url, req.notes)
    return {"success": True, "message": f"'{req.topic_or_url}' queued for the next run."}
