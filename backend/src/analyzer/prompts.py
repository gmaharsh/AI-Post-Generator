"""
prompts.py — Dynamic prompts built from a user's extracted profile.
No hardcoded person — works for any user who has onboarded.
"""

import json


def build_resume_context(profile: dict) -> str:
    """Builds the resume context block dynamically from a user's profile."""
    key_exp = profile.get("key_experiences", "[]")
    if isinstance(key_exp, str):
        try:
            key_exp_list = json.loads(key_exp)
        except Exception:
            key_exp_list = []
    else:
        key_exp_list = key_exp

    exp_block = ""
    for exp in key_exp_list:
        role = exp.get('role', '')
        company_exp = exp.get('company', '')
        achievement = exp.get('key_achievement', '')
        exp_block += f"\n- **{role} at {company_exp}**: {achievement}"

    # Pre-compute fallback outside f-string to avoid backslash-in-f-string error (Python < 3.12)
    exp_fallback = "\n- Experienced professional in their domain."
    exp_section = exp_block if exp_block else exp_fallback

    profile_summary = profile.get("profile_summary", "A researcher and practitioner in their field.")
    current_role = profile.get("current_role", "Researcher")
    current_company = profile.get("current_company", "their organization")
    skills = profile.get("skills", "Various technical skills.")

    return f"""
You are writing LinkedIn posts on behalf of a professional with the following background.
Always refer to this when bridging papers to their experience:

**Profile Summary:** {profile_summary}

**Current Role:** {current_role} at {current_company}

**Key Experiences:**{exp_section}

**Skills & Keywords:** {skills}
""".strip()


def build_few_shot_examples(profile: dict) -> str:
    """
    Generates 2 dynamic few-shot examples based on the user's profile.
    These give the LLM a concrete sense of the authentic voice to adopt.
    """
    name = profile.get("current_role", "Researcher")
    company = profile.get("current_company", "their organization")
    skills = profile.get("skills", "technical tools")
    skill_list = [s.strip() for s in skills.split(",")][:3]
    skill_str = ", ".join(skill_list) if skill_list else "technical tools"

    return f"""
--- EXAMPLE 1 ---
Paper: "A new framework for [topic in {skill_str}] achieves 3x performance improvement."
Technical Breakthrough: A novel approach combining {skill_str} reduces processing time from 12h to 4h.
Resume Connection: The author, a {name} at {company}, worked directly on similar workflows.
Draft Post:
"Something I've been working on just got validated in the literature.

A new paper on [topic] is showing 3x performance gains using approaches I've been applying at {company}.

Here's what the research shows that most people miss:

[Specific technical detail from paper]

When I was building [specific project], we ran into exactly this bottleneck. The direction this paper takes — [approach] — is the right one.

If you work in this space, this paper is worth reading.

🔗 [Link]"

--- EXAMPLE 2 ---
Paper: "Benchmark study comparing [tool A] vs [tool B] for [domain] tasks."
Technical Breakthrough: Rigorous head-to-head benchmark reveals [tool A] outperforms on [metric] by 18%.
Resume Connection: The author has hands-on experience with {skill_str} in production environments.
Draft Post:
"A benchmark paper just settled a debate I've had with colleagues.

[Tool A] vs [Tool B] — we've been using both at {company} and the performance gap on [specific workload] has always been noticeable.

This new study quantified it: 18% better [metric] with [tool A] under [conditions].

The conditions that matter: [specific technical condition].

Not surprising if you've worked with this at scale. Validating to see the data.

🔗 [Link]"
""".strip()


def build_generation_prompt(paper: dict, trends_text: str, feedback_history: list[dict], profile: dict) -> str:
    resume_context = build_resume_context(profile)
    few_shots = build_few_shot_examples(profile)

    feedback_block = ""
    if feedback_history:
        feedback_block = "\n\n**User Feedback from Recent Posts (apply these learnings):**\n"
        for fb in feedback_history:
            # Pre-extract values to avoid backslash-in-f-string (Python < 3.12)
            fb_date = fb['date']
            fb_score = fb['score']
            fb_text = fb['feedback']
            feedback_block += f'- [{fb_date}] Score {fb_score}/10: "{fb_text}"\n'

    return f"""{resume_context}

{few_shots}
{feedback_block}

**What's Currently Trending in This Field (LinkedIn/Industry):**
{trends_text}

---
Now write a new LinkedIn post for the following paper:

**Paper Title:** {paper['title']}
**Abstract:** {paper['abstract']}
**Journal/Source:** {paper['journal']}
**URL:** {paper.get('url', 'N/A')}

Write an authentic, first-person LinkedIn post in the author's voice that:
1. Opens with a specific, non-generic hook (not "I'm excited to share")
2. References a specific technical detail from the abstract
3. Connects it to their real professional experience
4. Ends with a genuine call to action

Return ONLY a JSON object with these exact keys:
{{
  "paper_title": "...",
  "technical_breakthrough": "One sentence describing the key innovation.",
  "resume_connection": "One sentence connecting paper to the author's specific experience.",
  "draft_post": "The full ~150-word LinkedIn post draft."
}}
"""


def build_evaluator_prompt(draft_post: str, paper_title: str) -> str:
    return f"""You are an expert LinkedIn content evaluator for scientists and professionals.

Score the following post about "{paper_title}" from 1-10:

1. **Authenticity** (3pts): First-person, sounds like a real practitioner, not a bot.
2. **Technical Depth** (3pts): Mentions specific technical details from the paper.
3. **Personal Connection** (2pts): Bridges to real professional experience.
4. **Engagement Hook** (2pts): Opens compellingly, ends with call to action.

Post:
---
{draft_post}
---

Return ONLY JSON:
{{
  "score": <1-10>,
  "critique": "One sentence on the weakest aspect.",
  "suggestion": "One concrete, actionable improvement."
}}
"""


def build_optimizer_prompt(draft_post: str, critique: str, suggestion: str) -> str:
    return f"""Rewrite this LinkedIn post applying the following improvement.

Critique: "{critique}"
Suggestion: "{suggestion}"

Original:
---
{draft_post}
---

Return ONLY the improved post text. No labels, no JSON.
"""
