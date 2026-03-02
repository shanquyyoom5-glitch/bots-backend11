from app.bots.base import ui_text, ui_options, ui_contact_form, ui_confirmation, ui_done
from app.services.email_service import send_team_email, send_user_ack_email

BUDGET_RANGES = [
    "Under 100k",
    "100k–200k",
    "200k–350k",
    "350k–500k",
    "500k+",
]

TIMELINE = [
    "Immediately",
    "Within 1–3 months",
    "Within 3–6 months",
    "6+ months",
    "Just browsing",
]

PROPERTY_TYPES = [
    "Apartment/Flat",
    "House",
    "Townhouse",
    "Commercial",
    "Not sure",
]

FOLLOW_UP = [
    "Yes — contact me",
    "Maybe later",
    "No thanks",
]

def handle(message: str, session: dict):
    step = session["step"]
    data = session["data"]
    msg = (message or "").strip()

    # Step 1: Greeting / Event info
    if step == 1:
        session["step"] = 2
        return (
            "Welcome to the Open House! 👋\n"
            "To check in, please share:\nName | Email | Phone",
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
        return (
            "Which property are you viewing today? (address / listing ref)",
            3,
            ui_text()
        )

    # Step 3: Property viewed
    if step == 3:
        data["property_viewed"] = msg
        session["step"] = 4
        return (
            "What type of property are you looking for?",
            4,
            ui_options(PROPERTY_TYPES)
        )

    # Step 4: Property type
    if step == 4:
        if msg not in PROPERTY_TYPES:
            return ("Please choose an option:", 4, ui_options(PROPERTY_TYPES))
        data["property_type"] = msg
        session["step"] = 5
        return (
            "What budget range are you considering?",
            5,
            ui_options(BUDGET_RANGES)
        )

    # Step 5: Budget
    if step == 5:
        if msg not in BUDGET_RANGES:
            return ("Please choose an option:", 5, ui_options(BUDGET_RANGES))
        data["budget_range"] = msg
        session["step"] = 6
        return (
            "Preferred areas/neighborhoods? (type a few areas or 'any')",
            6,
            ui_text()
        )

    # Step 6: Areas
    if step == 6:
        data["areas"] = msg
        session["step"] = 7
        return (
            "When are you hoping to move/buy?",
            7,
            ui_options(TIMELINE)
        )

    # Step 7: Timeline
    if step == 7:
        if msg not in TIMELINE:
            return ("Please choose an option:", 7, ui_options(TIMELINE))
        data["timeline"] = msg
        session["step"] = 8
        return (
            "Would you like us to follow up with suitable listings?",
            8,
            ui_options(FOLLOW_UP)
        )

    # Step 8: Follow-up consent
    if step == 8:
        if msg not in FOLLOW_UP:
            return ("Please choose an option:", 8, ui_options(FOLLOW_UP))
        data["follow_up"] = msg

        summary = (
            f"Name: {data.get('name')}\n"
            f"Email: {data.get('email')}\n"
            f"Phone: {data.get('phone')}\n"
            f"Property Viewed: {data.get('property_viewed')}\n"
            f"Looking For: {data.get('property_type')}\n"
            f"Budget: {data.get('budget_range')}\n"
            f"Areas: {data.get('areas')}\n"
            f"Timeline: {data.get('timeline')}\n"
            f"Follow-up: {data.get('follow_up')}\n"
        )
        data["summary"] = summary

        session["step"] = 9
        return (
            "Please confirm your check-in details. Type 'confirm' to submit:\n\n" + summary,
            9,
            ui_confirmation()
        )

    # Step 9: Confirm + email
    if step == 9:
        if msg.lower() != "confirm":
            return (
                "Please type 'confirm' to submit.\n\n" + data.get("summary", ""),
                9,
                ui_confirmation()
            )

        send_team_email(
            subject="New Open House Check-in",
            html_content=f"""
            <b>Bot:</b> Open House Check-in<br>
            <b>Name:</b> {data.get('name')}<br>
            <b>Email:</b> {data.get('email')}<br>
            <b>Phone:</b> {data.get('phone')}<br>
            <hr>
            <b>Property Viewed:</b> {data.get('property_viewed')}<br>
            <b>Looking For:</b> {data.get('property_type')}<br>
            <b>Budget:</b> {data.get('budget_range')}<br>
            <b>Areas:</b> {data.get('areas')}<br>
            <b>Timeline:</b> {data.get('timeline')}<br>
            <b>Follow-up:</b> {data.get('follow_up')}<br>
            """
        )
        send_user_ack_email(
            user_email=data.get("email"),
            user_name=data.get("name"),
            context="Open House Check-in"
        )

        session["step"] = 10
        return (
            "✅ Thanks for checking in! Our team will follow up if you requested it.",
            10,
            ui_done()
        )

    return ("Session completed.", None, ui_done())