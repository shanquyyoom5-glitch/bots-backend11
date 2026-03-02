from app.bots.base import ui_options, ui_text, ui_contact_form, ui_done
from app.services.openai_service import ask_openai
from app.services.email_service import send_team_email, send_user_ack_email

BUDGET = [
    "Under 100k",
    "100k–200k",
    "200k–350k",
    "350k–500k",
    "500k+",
]

PROPERTY_TYPES = [
    "Apartment/Flat",
    "House",
    "Townhouse",
    "Commercial",
    "Not sure",
]

IMPORTANCE = ["Low", "Medium", "High"]

AMENITIES = [
    "Schools",
    "Public transport",
    "Parks / green spaces",
    "Shopping / malls",
    "Restaurants / cafes",
    "Gym / fitness",
    "Quiet family area",
    "Nightlife / busy area",
]

FOLLOW_UP = ["Yes — connect me with an agent", "No thanks"]

def _build_prompt(data: dict) -> str:
    return f"""
You are a real-estate neighborhood & lifestyle guide.

User preferences:
- Budget: {data.get("budget")}
- Property type: {data.get("property_type")}
- Work/Commute: {data.get("commute")}
- Schools importance: {data.get("schools")}
- Safety importance: {data.get("safety")}
- Amenities: {data.get("amenities")}
- Notes: {data.get("notes")}

Task:
1) Suggest 3–5 suitable areas/neighborhoods (keep it general if city is unknown).
2) For each suggestion: give 2–3 bullet reasons.
3) Give 3 short follow-up questions to refine results (max 3).
4) Add a short disclaimer: info is general and should be verified.

Keep concise.
"""

def handle(message: str, session: dict):
    step = session["step"]
    data = session["data"]
    msg = (message or "").strip()

    # Step 1: Greeting
    if step == 1:
        session["step"] = 2
        return (
            "Hi! I’ll help you find suitable neighborhoods based on your lifestyle. "
            "First, what budget range are you considering?",
            2,
            ui_options(BUDGET)
        )

    # Step 2: Budget
    if step == 2:
        if msg not in BUDGET:
            return ("Please choose an option:", 2, ui_options(BUDGET))
        data["budget"] = msg
        session["step"] = 3
        return ("What type of property are you looking for?", 3, ui_options(PROPERTY_TYPES))

    # Step 3: Property type
    if step == 3:
        if msg not in PROPERTY_TYPES:
            return ("Please choose an option:", 3, ui_options(PROPERTY_TYPES))
        data["property_type"] = msg
        session["step"] = 4
        return (
            "Where do you need to commute to (work/school) and what’s your preferred commute time? "
            "Example: 'City Center, 30 minutes max' or 'remote/no commute'.",
            4,
            ui_text()
        )

    # Step 4: Commute
    if step == 4:
        data["commute"] = msg
        session["step"] = 5
        return ("How important are good schools to you?", 5, ui_options(IMPORTANCE))

    # Step 5: Schools importance
    if step == 5:
        if msg not in IMPORTANCE:
            return ("Please choose an option:", 5, ui_options(IMPORTANCE))
        data["schools"] = msg
        session["step"] = 6
        return ("How important is safety/low-crime feel to you?", 6, ui_options(IMPORTANCE))

    # Step 6: Safety importance
    if step == 6:
        if msg not in IMPORTANCE:
            return ("Please choose an option:", 6, ui_options(IMPORTANCE))
        data["safety"] = msg
        session["step"] = 7
        return (
            "Which amenities matter most? Type a few from this list (comma-separated):\n"
            + ", ".join(AMENITIES),
            7,
            ui_text()
        )

    # Step 7: Amenities
    if step == 7:
        data["amenities"] = msg
        session["step"] = 8
        return (
            "Any extra notes? (e.g., prefer quiet, pet-friendly, near metro, near parks) "
            "If none, type 'no'.",
            8,
            ui_text()
        )

    # Step 8: Notes → generate AI suggestions
    if step == 8:
        data["notes"] = "" if msg.lower() == "no" else msg

        prompt = _build_prompt(data)
        ai_reply = ask_openai(prompt)

        data["ai_reply"] = ai_reply

        session["step"] = 9
        return (
            ai_reply + "\n\nWould you like an agent to follow up with tailored options?",
            9,
            ui_options(FOLLOW_UP)
        )

    # Step 9: Follow-up choice
    if step == 9:
        if msg not in FOLLOW_UP:
            return ("Please choose an option:", 9, ui_options(FOLLOW_UP))
        data["follow_up"] = msg

        if msg == "No thanks":
            session["step"] = 10
            return ("✅ Got it! If you want, you can come back anytime to refine your preferences.", 10, ui_done())

        session["step"] = 10
        return ("Please share your contact details:\nName | Email | Phone", 10, ui_contact_form())

    # Step 10: Contact + email
    if step == 10:
        parts = [p.strip() for p in msg.split("|")]
        if len(parts) < 3:
            return ("Please send: Name | Email | Phone", 10, ui_contact_form())

        data["name"], data["email"], data["phone"] = parts[0], parts[1], parts[2]

        send_team_email(
            subject="Neighborhood Guide Lead (AI Suggestions)",
            html_content=f"""
            <b>Bot:</b> Neighborhood & Lifestyle Guide<br>
            <b>Budget:</b> {data.get('budget')}<br>
            <b>Property Type:</b> {data.get('property_type')}<br>
            <b>Commute:</b> {data.get('commute')}<br>
            <b>Schools Importance:</b> {data.get('schools')}<br>
            <b>Safety Importance:</b> {data.get('safety')}<br>
            <b>Amenities:</b> {data.get('amenities')}<br>
            <b>Notes:</b> {data.get('notes') or '-'}<br>
            <hr>
            <b>AI Suggestions:</b><br>
            <pre>{data.get('ai_reply')}</pre>
            <hr>
            <b>Name:</b> {data.get('name')}<br>
            <b>Email:</b> {data.get('email')}<br>
            <b>Phone:</b> {data.get('phone')}<br>
            """
        )
        send_user_ack_email(
            user_email=data.get("email"),
            user_name=data.get("name"),
            context="Neighborhood & Lifestyle Request"
        )

        session["step"] = 11
        return ("✅ Thanks! An agent will follow up with tailored neighborhood options.", 11, ui_done())

    return ("Session completed.", None, ui_done())