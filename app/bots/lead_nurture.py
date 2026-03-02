from app.bots.base import ui_options, ui_text, ui_contact_form, ui_confirmation, ui_done
from app.services.openai_service import ask_openai
from app.services.email_service import send_team_email, send_user_ack_email

STATUS = [
    "Still looking",
    "Paused for now",
    "Already purchased/rented",
    "Not interested",
]

PROPERTY_TYPES = [
    "Apartment/Flat",
    "House",
    "Townhouse",
    "Commercial",
    "Not sure",
]

BUDGET = [
    "Under 100k",
    "100k–200k",
    "200k–350k",
    "350k–500k",
    "500k+",
]

CONTACT_PREF = [
    "Email",
    "Phone call",
    "WhatsApp",
]

FOLLOWUP_CONSENT = [
    "Yes — send me relevant options",
    "No — do not contact",
]

def _followup_prompt(data: dict) -> str:
    return f"""
You are a real estate lead nurture assistant.
Write a short, friendly follow-up message (max 6 lines) for a lead.

Lead details:
- Name: {data.get("name")}
- Status: {data.get("status")}
- Property type: {data.get("property_type")}
- Budget: {data.get("budget")}
- Areas: {data.get("areas")}
- Timeline: {data.get("timeline")}
- Contact preference: {data.get("contact_pref")}
- Consent: {data.get("consent")}

Goal:
If consent is "Yes", invite them to share any listings they liked and offer 2 next steps (viewings / shortlist).
If consent is "No" or status is not interested, acknowledge politely and confirm no further contact.

Keep it professional and not pushy.
"""

def handle(message: str, session: dict):
    step = session["step"]
    data = session["data"]
    msg = (message or "").strip()

    # Step 1: Greeting + contact
    if step == 1:
        session["step"] = 2
        return (
            "Hi! I can help update your property search and re-connect you with relevant options.\n"
            "Please share: Name | Email | Phone",
            2,
            ui_contact_form()
        )

    # Step 2: Contact
    if step == 2:
        parts = [p.strip() for p in msg.split("|")]
        if len(parts) < 3:
            return ("Please send: Name | Email | Phone", 2, ui_contact_form())

        data["name"], data["email"], data["phone"] = parts[0], parts[1], parts[2]
        session["step"] = 3
        return ("What’s your current status?", 3, ui_options(STATUS))

    # Step 3: Status
    if step == 3:
        if msg not in STATUS:
            return ("Please choose an option:", 3, ui_options(STATUS))
        data["status"] = msg

        # If not interested / already done, still ask consent quickly
        if msg in ["Already purchased/rented", "Not interested"]:
            session["step"] = 7
            return ("Would you like us to contact you in the future?", 7, ui_options(FOLLOWUP_CONSENT))

        session["step"] = 4
        return ("What type of property are you looking for?", 4, ui_options(PROPERTY_TYPES))

    # Step 4: Property type
    if step == 4:
        if msg not in PROPERTY_TYPES:
            return ("Please choose an option:", 4, ui_options(PROPERTY_TYPES))
        data["property_type"] = msg
        session["step"] = 5
        return ("What budget range are you considering?", 5, ui_options(BUDGET))

    # Step 5: Budget
    if step == 5:
        if msg not in BUDGET:
            return ("Please choose an option:", 5, ui_options(BUDGET))
        data["budget"] = msg
        session["step"] = 6
        return ("Preferred areas/neighborhoods? (type a few or 'any')", 6, ui_text())

    # Step 6: Areas + timeline
    if step == 6:
        data["areas"] = msg
        session["step"] = 7
        return (
            "Would you like us to send you relevant options as they come up?",
            7,
            ui_options(FOLLOWUP_CONSENT)
        )

    # Step 7: Consent
    if step == 7:
        if msg not in FOLLOWUP_CONSENT:
            return ("Please choose an option:", 7, ui_options(FOLLOWUP_CONSENT))
        data["consent"] = msg

        # If no consent, we can finish after confirmation
        session["step"] = 8
        return ("Preferred contact method?", 8, ui_options(CONTACT_PREF))

    # Step 8: Contact preference
    if step == 8:
        if msg not in CONTACT_PREF:
            return ("Please choose an option:", 8, ui_options(CONTACT_PREF))
        data["contact_pref"] = msg
        session["step"] = 9
        return ("Any timeline notes? (e.g., 'buying in 2 months'). If none type 'no'.", 9, ui_text())

    # Step 9: Timeline notes + AI follow-up + confirm
    if step == 9:
        data["timeline"] = "" if msg.lower() == "no" else msg

        ai_msg = ask_openai(_followup_prompt(data))
        data["ai_followup_message"] = ai_msg

        summary = (
            f"Name: {data.get('name')}\n"
            f"Email: {data.get('email')}\n"
            f"Phone: {data.get('phone')}\n"
            f"Status: {data.get('status')}\n"
            f"Property type: {data.get('property_type', '-')}\n"
            f"Budget: {data.get('budget', '-')}\n"
            f"Areas: {data.get('areas', '-')}\n"
            f"Timeline: {data.get('timeline') or '-'}\n"
            f"Consent: {data.get('consent')}\n"
            f"Contact preference: {data.get('contact_pref')}\n"
        )
        data["summary"] = summary

        session["step"] = 10
        return (
            "Please confirm to submit these updates to our team. Type 'confirm' to proceed.\n\n"
            + summary
            + "\nAI Follow-up Draft:\n"
            + ai_msg,
            10,
            ui_confirmation()
        )

    # Step 10: Confirm + email
    if step == 10:
        if msg.lower() != "confirm":
            return (
                "Please type 'confirm' to submit.\n\n" + data.get("summary", ""),
                10,
                ui_confirmation()
            )

        send_team_email(
            subject="Lead Re-Engagement / Nurture Update",
            html_content=f"""
            <b>Bot:</b> Lead Re-Engagement & Nurture<br>
            <b>Name:</b> {data.get('name')}<br>
            <b>Email:</b> {data.get('email')}<br>
            <b>Phone:</b> {data.get('phone')}<br>
            <hr>
            <b>Status:</b> {data.get('status')}<br>
            <b>Property Type:</b> {data.get('property_type', '-')}<br>
            <b>Budget:</b> {data.get('budget', '-')}<br>
            <b>Areas:</b> {data.get('areas', '-')}<br>
            <b>Timeline:</b> {data.get('timeline') or '-'}<br>
            <b>Consent:</b> {data.get('consent')}<br>
            <b>Contact Preference:</b> {data.get('contact_pref')}<br>
            <hr>
            <b>AI Follow-up Draft:</b><br>
            <pre>{data.get('ai_followup_message')}</pre>
            """
        )
        send_user_ack_email(
            user_email=data.get("email"),
            user_name=data.get("name"),
            context="Lead Preferences Update"
        )

        session["step"] = 11
        return (
            "✅ Thanks! Your preferences have been updated. Our team will follow up based on your consent.",
            11,
            ui_done()
        )

    return ("Session completed.", None, ui_done())