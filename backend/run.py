"""
run.py — Daily Cron Job Entrypoint.
Run manually or via cron / GitHub Actions at 6:00 AM EST.

Usage:
  cd backend
  source .venv/bin/activate
  python run.py

Or with a custom topic:
  python run.py --topic "scRNA-seq AND Lung Fibrosis"
"""

import argparse
import sys
import os

# Ensure src is importable when run from backend/
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from src.graph import run_workflow

DEFAULT_TOPICS = [
    "Spatial Transcriptomics OR Single-cell RNA-seq",
    "Nextflow Pipeline Optimization Bioinformatics",
    "Genomics Machine Learning 2025",
]


def main():
    parser = argparse.ArgumentParser(description="AI Post Generator — Daily Run")
    parser.add_argument("--topic", type=str, default=None, help="Custom topic override")
    parser.add_argument("--thread-id", type=str, default="daily", help="LangGraph thread ID")
    args = parser.parse_args()

    if args.topic:
        topics = [args.topic]
    else:
        topics = DEFAULT_TOPICS

    for topic in topics:
        run_workflow(topic=topic, thread_id=args.thread_id)


if __name__ == "__main__":
    main()
