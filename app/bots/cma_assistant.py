from app.bots.base import ui_text, ui_options, ui_contact_form, ui_confirmation, ui_done
from app.services.openai_service import ask_openai
from app.services.email_service import send_team_email, send_user_ack_email

PROPERTY_CONDITION = ["Needs work", "Average", "Good", "Recently renovated"]
PURPOSE = ["Listing (Seller)", "Buying (Buyer)", "Pricing check (Internal)"]
FOLLOW_UP = ["Yes — email this summary to the team", "No thanks"]

def _prompt(data: dict) -> str:
    return f"""
You are an internal assistant helping a real estate agent prepare a Comparative Market Analysis (CMA).
Generate a structured CMA outline (not a final valuation). Keep it concise and practical.

Subject property details:
- Purpose: {data.get("purpose")}
- Address/Area: {data.get("address")}
- Property type: {data.get("property_type")}
- Bedrooms: {data.get("beds")}
- Bathrooms: {data.get("baths")}
- Size: {data.get("size")}
- Condition: {data.get("condition")}
- Key upgrades/features: {data.get("features")}
- Notes: {data.get("notes")}

Output format:
1) Quick property summary (2–3 bullets)
2) Recommended comp selection criteria (3–5 bullets)
3) Suggested comp grid headings (bulleted list)
4) Pricing strategy talking points (5–7 bullets)
5) Questions to ask the client (max 5)
Add a short disclaimer: final pricing depends on verified comps and market data.
"""

def handle(message: str, session: dict):
    step = session["step"]
    data = session["data"]
    msg = (message or "").strip()

    # Step 1
    if step == 1:
        session["step"] = 2
        return (
            "Hi! I’ll help you prepare a CMA outline. What is this CMA for?",
            2,
            ui_options(PURPOSE)
        )

    # Step 2: purpose
    if step == 2:
        if msg not in PURPOSE:
            return ("Please choose an option:", 2, ui_options(PURPOSE))
        data["purpose"] = msg
        session["step"] = 3
        return ("Enter the subject property address/area (or listing ref):", 3, ui_text())

    # Step 3: address
    if step == 3:
        data["address"] = msg
        session["step"] = 4
        return ("Property type? (e.g., House, Apartment, Townhouse)", 4, ui_text())

    # Step 4: property type
    if step == 4:
        data["property_type"] = msg
        session["step"] = 5
        return ("Bedrooms? (number)", 5, ui_text())

    # Step 5: beds
    if step == 5:
        data["beds"] = msg
        session["step"] = 6
        return ("Bathrooms? (number)", 6, ui_text())

    # Step 6: baths
    if step == 6:
        data["baths"] = msg
        session["step"] = 7
        return ("Size? (e.g., 1200 sqft / 110 sqm) If unknown type 'unknown'.", 7, ui_text())

    # Step 7: size
    if step == 7:
        data["size"] = msg
        session["step"] = 8
        return ("Overall condition?", 8, ui_options(PROPERTY_CONDITION))

    # Step 8: condition
    if step == 8:
        if msg not in PROPERTY_CONDITION:
            return ("Please choose an option:", 8, ui_options(PROPERTY_CONDITION))
        data["condition"] = msg
        session["step"] = 9
        return ("Key upgrades/features? (comma-separated, e.g., new kitchen, corner plot)", 9, ui_text())

    # Step 9: features
    if step == 9:
        data["features"] = msg
        session["step"] = 10
        return ("Any extra notes? (e.g., parking, view, floor level, school zone). Type 'no' if none.", 10, ui_text())

    # Step 10: generate AI outline
    if step == 10:
        data["notes"] = "" if msg.lower() == "no" else msg

        outline = ask_openai(_prompt(data))
        data["outline"] = outline

        session["step"] = 11
        return (
            "Here’s a CMA outline draft:\n\n"
            + outline
            + "\n\nWould you like me to email this summary to the team?",
            11,
            ui_options(FOLLOW_UP)
        )

    # Step 11: follow-up choice
    if step == 11:
        if msg not in FOLLOW_UP:
            return ("Please choose an option:", 11, ui_options(FOLLOW_UP))

        if msg == "No thanks":
            session["step"] = 12
            return ("✅ Done! You can copy this outline into your CMA template.", 12, ui_done())

        session["step"] = 12
        return ("Please provide your details (Agent Name | Email | Phone):", 12, ui_contact_form())

    # Step 12: contact + email
    if step == 12:
        parts = [p.strip() for p in msg.split("|")]
        if len(parts) < 3:
            return ("Please send: Agent Name | Email | Phone", 12, ui_contact_form())

        data["agent_name"], data["agent_email"], data["agent_phone"] = parts[0], parts[1], parts[2]

        send_team_email(
            subject="CMA Outline Draft (Agent Tool)",
            html_content=f"""
            <b>Bot:</b> CMA Preparation Assistant<br>
            <b>Purpose:</b> {data.get('purpose')}<br>
            <b>Subject:</b> {data.get('address')}<br>
            <b>Type:</b> {data.get('property_type')}<br>
            <b>Beds/Baths:</b> {data.get('beds')} / {data.get('baths')}<br>
            <b>Size:</b> {data.get('size')}<br>
            <b>Condition:</b> {data.get('condition')}<br>
            <b>Features:</b> {data.get('features')}<br>
            <b>Notes:</b> {data.get('notes') or '-'}<br>
            <hr>
            <b>AI CMA Outline:</b><br>
            <pre>{data.get('outline')}</pre>
            <hr>
            <b>Agent:</b> {data.get('agent_name')}<br>
            <b>Email:</b> {data.get('agent_email')}<br>
            <b>Phone:</b> {data.get('agent_phone')}<br>
            """
        )
        send_user_ack_email(
            user_email=data.get("agent_email"),
            user_name=data.get("agent_name"),
            context="CMA Outline Draft"
        )

        session["step"] = 13
        return ("✅ Sent! Check your inbox/team inbox for the CMA outline draft.", 13, ui_done())

    return ("Session completed.", None, ui_done())