from app.bots.base import ui_options, ui_text, ui_contact_form, ui_confirmation, ui_done
from app.services.email_service import send_team_email, send_user_ack_email

CONDITIONS = [
    "Subject to survey",
    "Subject to mortgage approval",
    "Chain-free (no chain)",
    "Include appliances/fixtures",
    "Other (I will type it)",
    "No special conditions",
]

TIMELINES = [
    "ASAP (2–4 weeks)",
    "4–6 weeks",
    "6–8 weeks",
    "Flexible / Not sure",
]

def handle(message: str, session: dict):
    step = session["step"]
    data = session["data"]
    msg = (message or "").strip()

    # Step 1: Greeting
    if step == 1:
        session["step"] = 2
        return (
            "Hi! I can help you build a formal property offer. "
            "First, please share the property address or listing link/reference.",
            2,
            ui_text()
        )

    # Step 2: Property info
    if step == 2:
        data["property"] = msg
        session["step"] = 3
        return (
            "What offer price would you like to make? (Example: 250000 or 250k)",
            3,
            ui_text()
        )

    # Step 3: Offer price
    if step == 3:
        data["offer_price"] = msg
        session["step"] = 4
        return (
            "Any conditions to include with your offer?",
            4,
            ui_options(CONDITIONS)
        )

    # Step 4: Conditions
    if step == 4:
        if msg not in CONDITIONS:
            return ("Please choose one of the options:", 4, ui_options(CONDITIONS))

        data["condition_choice"] = msg

        if msg == "Other (I will type it)":
            session["step"] = 5
            return (
                "Please type your conditions clearly (one line is fine).",
                5,
                ui_text()
            )

        # If not "Other", skip to timeline
        data["conditions"] = msg
        session["step"] = 6
        return (
            "What is your preferred timeline to proceed?",
            6,
            ui_options(TIMELINES)
        )

    # Step 5: Custom conditions text
    if step == 5:
        data["conditions"] = msg
        session["step"] = 6
        return (
            "What is your preferred timeline to proceed?",
            6,
            ui_options(TIMELINES)
        )

    # Step 6: Timeline
    if step == 6:
        if msg not in TIMELINES:
            return ("Please choose one of the options:", 6, ui_options(TIMELINES))

        data["timeline"] = msg
        session["step"] = 7
        return (
            "Any additional notes for the agent? (Example: max budget, flexibility, preferred completion date)",
            7,
            ui_text()
        )

    # Step 7: Notes (optional)
    if step == 7:
        data["notes"] = msg
        session["step"] = 8
        return (
            "Please provide your contact details:\nName | Email | Phone",
            8,
            ui_contact_form()
        )

    # Step 8: Contact details
    if step == 8:
        parts = [p.strip() for p in msg.split("|")]
        if len(parts) < 3:
            return (
                "Please send details exactly like this:\nName | Email | Phone",
                8,
                ui_contact_form()
            )

        data["name"] = parts[0]
        data["email"] = parts[1]
        data["phone"] = parts[2]

        # Build clean summary for confirmation + email
        summary = (
            f"**Property:** {data.get('property')}\n"
            f"**Offer Price:** {data.get('offer_price')}\n"
            f"**Conditions:** {data.get('conditions')}\n"
            f"**Timeline:** {data.get('timeline')}\n"
            f"**Notes:** {data.get('notes') or '-'}\n"
            f"**Buyer:** {data.get('name')} | {data.get('email')} | {data.get('phone')}\n"
        )
        data["summary"] = summary

        session["step"] = 9
        return (
            "Please confirm the offer summary below. Type **confirm** to submit:\n\n"
            + summary,
            9,
            ui_confirmation()
        )

    # Step 9: Confirm + send email
    if step == 9:
        if msg.lower() != "confirm":
            return (
                "Please type **confirm** to submit the offer to our team.\n\n"
                + data.get("summary", ""),
                9,
                ui_confirmation()
            )

        send_team_email(
            subject="New Property Offer (Offer Builder Bot)",
            html_content=f"""
            <b>Bot:</b> Offer Builder<br>
            <b>Property:</b> {data.get('property')}<br>
            <b>Offer Price:</b> {data.get('offer_price')}<br>
            <b>Conditions:</b> {data.get('conditions')}<br>
            <b>Timeline:</b> {data.get('timeline')}<br>
            <b>Notes:</b> {data.get('notes') or '-'}<br>
            <hr>
            <b>Name:</b> {data.get('name')}<br>
            <b>Email:</b> {data.get('email')}<br>
            <b>Phone:</b> {data.get('phone')}<br>
            """
        )
        send_user_ack_email(
            user_email=data.get("email"),
            user_name=data.get("name"),
            context="Property Offer"
        )

        session["step"] = 10
        return (
            "✅ Thanks! Your offer details have been sent to our team. We’ll contact you shortly.",
            10,
            ui_done()
        )

    return ("Session completed.", None, ui_done())