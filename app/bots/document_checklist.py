from app.bots.base import ui_options, ui_contact_form, ui_confirmation, ui_done
from app.services.openai_service import ask_openai
from app.services.email_service import send_team_email, send_user_ack_email

ROLES = [
    "Buyer",
    "Seller",
    "Tenant",
    "Landlord"
]

def _build_prompt(role: str) -> str:
    return f"""
You are a real estate documentation assistant.

Generate a concise document checklist for a {role}.
Include:
- Mandatory documents
- Financial documents
- Identity verification
- Any optional but recommended documents

Keep it structured in bullet points.
Do not add long explanations.
"""

def handle(message: str, session: dict):
    step = session["step"]
    data = session["data"]
    msg = (message or "").strip()

    # Step 1 – Greeting
    if step == 1:
        session["step"] = 2
        return (
            "Hi! I can generate your required document checklist.\n"
            "Are you a Buyer, Seller, Tenant, or Landlord?",
            2,
            ui_options(ROLES)
        )

    # Step 2 – Role selection
    if step == 2:
        if msg not in ROLES:
            return ("Please choose an option:", 2, ui_options(ROLES))

        data["role"] = msg

        checklist = ask_openai(_build_prompt(msg))
        data["checklist"] = checklist

        session["step"] = 3
        return (
            f"Here’s your document checklist for a {msg}:\n\n"
            f"{checklist}\n\n"
            "Would you like this checklist emailed to you?",
            3,
            ui_options(["Yes", "No"])
        )

    # Step 3 – Email choice
    if step == 3:
        if msg not in ["Yes", "No"]:
            return ("Please choose Yes or No:", 3, ui_options(["Yes", "No"]))

        if msg == "No":
            session["step"] = 4
            return ("✅ Done! Let me know if you need anything else.", 4, ui_done())

        session["step"] = 4
        return (
            "Please provide your details:\nName | Email | Phone",
            4,
            ui_contact_form()
        )

    # Step 4 – Contact + send email
    if step == 4:
        parts = [p.strip() for p in msg.split("|")]
        if len(parts) < 3:
            return ("Please send: Name | Email | Phone", 4, ui_contact_form())

        data["name"], data["email"], data["phone"] = parts[0], parts[1], parts[2]

        send_team_email(
            subject=f"Document Checklist Request ({data.get('role')})",
            html_content=f"""
            <b>Bot:</b> Document Checklist & Reminder<br>
            <b>Role:</b> {data.get('role')}<br>
            <hr>
            <b>Checklist:</b><br>
            <pre>{data.get('checklist')}</pre>
            <hr>
            <b>Name:</b> {data.get('name')}<br>
            <b>Email:</b> {data.get('email')}<br>
            <b>Phone:</b> {data.get('phone')}<br>
            """
        )
        send_user_ack_email(
            user_email=data.get("email"),
            user_name=data.get("name"),
            context="Document Checklist"
        )

        session["step"] = 5
        return ("✅ Checklist has been sent to your email.", 5, ui_done())

    return ("Session completed.", None, ui_done())