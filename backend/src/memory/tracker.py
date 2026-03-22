"""
tracker.py — Multi-tenant SQLite/Postgres persistence layer.
Models: User, UserProfile, ProcessedPaper, GeneratedPost, UserFeedback, UserInputQueue
"""

import os
from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel, Session, create_engine, select, Relationship

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/memory.sqlite3")
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
)


# ─── Models ───────────────────────────────────────────────────────────────────

class User(SQLModel, table=True):
    """Platform user — created on first Google OAuth login."""
    id: Optional[int] = Field(default=None, primary_key=True)
    google_id: str = Field(index=True, unique=True)
    email: str = Field(index=True, unique=True)
    name: str
    picture: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UserProfile(SQLModel, table=True):
    """Stores extracted context from resume + LinkedIn for each user."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True, unique=True)
    linkedin_url: Optional[str] = None
    resume_raw_text: Optional[str] = None   # Full extracted text from PDF
    profile_summary: Optional[str] = None   # LLM-generated summary of expertise
    skills: Optional[str] = None            # Comma-separated skill list
    current_role: Optional[str] = None
    current_company: Optional[str] = None
    key_experiences: Optional[str] = None   # JSON string of past roles
    preferred_topics: Optional[str] = None  # Comma-separated user-defined topics
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ProcessedPaper(SQLModel, table=True):
    """Tracks papers processed per user to avoid re-processing."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    paper_id: str = Field(index=True)
    title: str
    source: str                              # "pubmed" | "biorxiv"
    processed_at: datetime = Field(default_factory=datetime.utcnow)


class GeneratedPost(SQLModel, table=True):
    """Every AI-drafted LinkedIn post, per user."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    paper_id: str
    paper_title: str
    technical_breakthrough: str
    resume_connection: str
    draft_post: str
    score: Optional[float] = None           # Internal evaluator score
    user_score: Optional[int] = None        # User daily rating (1–10)
    user_feedback_text: Optional[str] = None
    tokens_used: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UserInputQueue(SQLModel, table=True):
    """User-queued topics or papers for the next agent run."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    topic_or_url: str
    notes: Optional[str] = None
    added_at: datetime = Field(default_factory=datetime.utcnow)
    processed: bool = Field(default=False)


# ─── Init ─────────────────────────────────────────────────────────────────────

def init_db():
    os.makedirs("data", exist_ok=True)
    SQLModel.metadata.create_all(engine)


# ─── User Operations ─────────────────────────────────────────────────────────

def upsert_user(google_id: str, email: str, name: str, picture: str = "") -> User:
    with Session(engine) as session:
        user = session.exec(select(User).where(User.google_id == google_id)).first()
        if user:
            return user
        user = User(google_id=google_id, email=email, name=name, picture=picture)
        session.add(user)
        session.commit()
        session.refresh(user)
        return user


def get_user_by_google_id(google_id: str) -> Optional[User]:
    with Session(engine) as session:
        return session.exec(select(User).where(User.google_id == google_id)).first()


# ─── Profile Operations ───────────────────────────────────────────────────────

def save_user_profile(user_id: int, data: dict) -> UserProfile:
    with Session(engine) as session:
        profile = session.exec(select(UserProfile).where(UserProfile.user_id == user_id)).first()
        if profile:
            for k, v in data.items():
                setattr(profile, k, v)
            profile.updated_at = datetime.utcnow()
        else:
            profile = UserProfile(user_id=user_id, **data)
        session.add(profile)
        session.commit()
        session.refresh(profile)
        return profile


def get_user_profile(user_id: int) -> Optional[UserProfile]:
    with Session(engine) as session:
        return session.exec(select(UserProfile).where(UserProfile.user_id == user_id)).first()


# ─── Paper Tracking ───────────────────────────────────────────────────────────

def is_paper_processed(user_id: int, paper_id: str) -> bool:
    with Session(engine) as session:
        return session.exec(
            select(ProcessedPaper).where(
                ProcessedPaper.user_id == user_id,
                ProcessedPaper.paper_id == paper_id,
            )
        ).first() is not None


def mark_paper_processed(user_id: int, paper_id: str, title: str, source: str):
    with Session(engine) as session:
        session.add(ProcessedPaper(user_id=user_id, paper_id=paper_id, title=title, source=source))
        session.commit()


# ─── Post Operations ─────────────────────────────────────────────────────────

def save_generated_post(user_id: int, data: dict) -> int:
    with Session(engine) as session:
        post = GeneratedPost(user_id=user_id, **data)
        session.add(post)
        session.commit()
        session.refresh(post)
        return post.id


def get_recent_posts(user_id: int, days: int = 30) -> list[GeneratedPost]:
    from datetime import timedelta
    cutoff = datetime.utcnow() - timedelta(days=days)
    with Session(engine) as session:
        return session.exec(
            select(GeneratedPost)
            .where(GeneratedPost.user_id == user_id, GeneratedPost.created_at >= cutoff)
            .order_by(GeneratedPost.created_at.desc())
        ).all()


def update_user_feedback(post_id: int, user_id: int, score: int, feedback_text: str):
    with Session(engine) as session:
        post = session.get(GeneratedPost, post_id)
        if post and post.user_id == user_id:
            post.user_score = score
            post.user_feedback_text = feedback_text
            session.add(post)
            session.commit()


def get_recent_user_feedback(user_id: int, limit: int = 5) -> list[dict]:
    with Session(engine) as session:
        rows = session.exec(
            select(GeneratedPost)
            .where(GeneratedPost.user_id == user_id, GeneratedPost.user_feedback_text != None)
            .order_by(GeneratedPost.created_at.desc())
            .limit(limit)
        ).all()
    return [
        {"score": r.user_score, "feedback": r.user_feedback_text, "date": r.created_at.strftime("%Y-%m-%d")}
        for r in rows
    ]


# ─── Queue Operations ─────────────────────────────────────────────────────────

def get_pending_user_queue(user_id: int) -> list[UserInputQueue]:
    with Session(engine) as session:
        return session.exec(
            select(UserInputQueue)
            .where(UserInputQueue.user_id == user_id, UserInputQueue.processed == False)
        ).all()


def mark_queue_item_processed(item_id: int):
    with Session(engine) as session:
        item = session.get(UserInputQueue, item_id)
        if item:
            item.processed = True
            session.add(item)
            session.commit()


def add_to_queue(user_id: int, topic_or_url: str, notes: str = ""):
    with Session(engine) as session:
        session.add(UserInputQueue(user_id=user_id, topic_or_url=topic_or_url, notes=notes))
        session.commit()
