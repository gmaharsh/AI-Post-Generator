"""
notifier.py — Email-only NotificationEngine.
Sends beautifully formatted HTML email with the draft post to the user.
Twilio / SMS removed — delivery is email only.
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime


def send_email(post_data: dict, post_id: int, to_email: str, user_name: str = ""):
    """
    Sends a formatted HTML email for a single post draft.
    Uses SMTP (Gmail or any provider) configured in .env.
    """
    email_from = os.getenv("EMAIL_FROM", "")
    email_password = os.getenv("EMAIL_PASSWORD", "")
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))

    if not email_from or not to_email:
        print("[NotificationEngine] Email credentials not configured. Skipping.")
        return False

    today = datetime.now().strftime("%B %d, %Y")
    first_name = user_name.split()[0] if user_name else "there"

    html_body = f"""
    <html><body style="font-family:Inter,Arial,sans-serif;max-width:680px;margin:auto;color:#1a1a2e;background:#f8f4ff;">
      <!-- Header -->
      <div style="background:linear-gradient(135deg,#7c3aed,#4f46e5);padding:32px;border-radius:16px 16px 0 0;text-align:center;">
        <div style="font-size:32px;">🧬</div>
        <h1 style="color:white;margin:8px 0 4px;font-size:22px;font-weight:800;">Your AI Post Pitch</h1>
        <p style="color:rgba(255,255,255,0.8);margin:0;font-size:14px;">{today} &nbsp;·&nbsp; Ready for your review</p>
      </div>

      <!-- Body -->
      <div style="background:white;padding:32px;border-radius:0 0 16px 16px;border:1px solid #ede9fe;border-top:none;">
        <p style="margin:0 0 20px;font-size:15px;color:#374151;">Hi {first_name} 👋, here's a high-value paper we found for you today.</p>

        <!-- Paper title -->
        <h2 style="font-size:17px;color:#4f46e5;margin:0 0 18px;line-height:1.5;">📄 {post_data['paper_title']}</h2>

        <!-- Why it matters -->
        <div style="background:#f5f3ff;border-left:4px solid #7c3aed;padding:14px 16px;border-radius:0 8px 8px 0;margin-bottom:16px;">
          <strong style="font-size:11px;letter-spacing:.06em;color:#7c3aed;text-transform:uppercase;">🔬 Why It Matters</strong>
          <p style="margin:6px 0 0;font-size:14px;color:#374151;line-height:1.6;">{post_data['technical_breakthrough']}</p>
        </div>

        <!-- Your connection -->
        <div style="background:#f0fdf4;border-left:4px solid #10b981;padding:14px 16px;border-radius:0 8px 8px 0;margin-bottom:16px;">
          <strong style="font-size:11px;letter-spacing:.06em;color:#10b981;text-transform:uppercase;">🎯 Your Hook</strong>
          <p style="margin:6px 0 0;font-size:14px;color:#374151;line-height:1.6;">{post_data['resume_connection']}</p>
        </div>

        <!-- Draft post -->
        <div style="background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:18px;margin-bottom:24px;">
          <strong style="font-size:11px;letter-spacing:.06em;color:#d97706;text-transform:uppercase;">✍️ Your Draft (copy and paste to LinkedIn)</strong>
          <pre style="white-space:pre-wrap;font-family:Inter,Arial,sans-serif;margin:10px 0 0;font-size:14px;line-height:1.8;color:#1f2937;">{post_data['draft_post']}</pre>
        </div>

        <!-- CTA buttons -->
        <div style="text-align:center;margin-bottom:20px;">
          <a href="http://localhost:3000"
             style="display:inline-block;background:linear-gradient(135deg,#7c3aed,#4f46e5);color:white;
                    text-decoration:none;padding:12px 28px;border-radius:10px;font-size:14px;font-weight:700;margin:0 8px;">
            ⭐ Rate This Draft
          </a>
          <a href="http://localhost:3000"
             style="display:inline-block;background:white;color:#4f46e5;border:2px solid #4f46e5;
                    text-decoration:none;padding:10px 24px;border-radius:10px;font-size:14px;font-weight:700;margin:0 8px;">
            📋 View All Posts
          </a>
        </div>

        <p style="font-size:12px;color:#9ca3af;text-align:center;margin:0;">
          Internal Quality Score: {post_data.get('score', 'N/A')}/10 &nbsp;·&nbsp; Post #{post_id}
        </p>
      </div>

      <p style="text-align:center;font-size:11px;color:#9ca3af;margin-top:16px;padding-bottom:16px;">
        PostIQ AI — Your daily content agent. Running every day at 6:00 AM EST.
      </p>
    </body></html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"🧬 Your LinkedIn Draft — {post_data['paper_title'][:55]}..."
    msg["From"] = f"PostIQ AI <{email_from}>"
    msg["To"] = to_email
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(smtp_host, smtp_port) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.login(email_from, email_password)
            smtp.sendmail(email_from, to_email, msg.as_string())
        print(f"[NotificationEngine] Email sent → {to_email}")
        return True
    except Exception as e:
        print(f"[NotificationEngine] Email failed: {e}")
        return False


def notify(post_data: dict, post_id: int, to_email: str, user_name: str = ""):
    """Single entrypoint for all notifications."""
    send_email(post_data, post_id, to_email, user_name)
