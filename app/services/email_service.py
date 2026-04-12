import os
from app.core.config import SENDGRID_API_KEY, SENDGRID_FROM_EMAIL, TEAM_EMAIL, PUBLIC_BASE_URL

DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() == "true"

def send_team_email(subject: str, html_content: str):
    if DEMO_MODE:
        print("[email] Demo mode ON — team email skipped.")
        return

    if not SENDGRID_API_KEY or not SENDGRID_FROM_EMAIL or not TEAM_EMAIL:
        print("[email] Missing env vars. Email skipped.")
        return

    try:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail

        message = Mail(
            from_email=SENDGRID_FROM_EMAIL,
            to_emails=TEAM_EMAIL,
            subject=subject,
            html_content=html_content
        )

        sg = SendGridAPIClient(SENDGRID_API_KEY)
        sg.send(message)
        print("[email] Sent successfully.")
    except Exception as e:
        print(f"[email] Failed: {e}")

def send_user_ack_email(user_email: str, user_name: str, context: str):
    """
    Sends a simple confirmation/thank-you email to the user.
    context examples: "Mortgage Pre-Qualification", "Offer Builder", etc.
    """
    if not SENDGRID_API_KEY or not SENDGRID_FROM_EMAIL:
        print("[email] Missing env vars. User ack email skipped.")
        return

    if not user_email or "@" not in user_email:
        print("[email] Invalid user email. User ack email skipped.")
        return

    subject = f"Thanks — we received your {context}"
    html_content = f"""
    <div style="font-family: Arial, sans-serif; line-height: 1.5;">
      <p>Hi {user_name or "there"},</p>

      <p>Thank you — we’ve received your <b>{context}</b> details.</p>

      <p>Our team will review your information and contact you shortly.</p>

      <p style="color:#666; font-size:12px;">
        If you didn’t submit this request, you can ignore this email.
      </p>

      <p>— Support Team</p>
    </div>
    """

    try:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail

        message = Mail(
            from_email=SENDGRID_FROM_EMAIL,
            to_emails=user_email,
            subject=subject,
            html_content=html_content,
        )

        sg = SendGridAPIClient(SENDGRID_API_KEY)
        sg.send(message)
        print("[email] User ack sent successfully.")
    except Exception as e:
        print(f"[email] User ack failed: {e}")