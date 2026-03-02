import json
from app.bots.base import (
    ui_text,
    ui_options,
    ui_file_upload,
    ui_contact_form,
    ui_confirmation,
    ui_done,
)
from app.services.email_service import send_team_email, send_user_ack_email
from app.core.config import PUBLIC_BASE_URL

ISSUE_TYPES = [
    "Plumbing",
    "Electrical",
    "Heating / Boiler",
    "Appliance Issue",
    "Structural / Damage",
    "Other",
]

URGENCY_LEVELS = [
    "Low (can wait a few days)",
    "Medium (within 1–2 days)",
    "High (urgent)",
    "Emergency (immediate attention required)",
]

def handle(message: str, session: dict):
    step = session["step"]
    data = session["data"]
    msg = (message or "").strip()

    # Step 1: Greeting
    if step == 1:
        session["step"] = 2
        return (
            "Hi! I can help you submit a maintenance request.\n"
            "First, please provide the property address or unit number.",
            2,
            ui_text()
        )

    # Step 2: Property
    if step == 2:
        data["property"] = msg
        session["step"] = 3
        return (
            "What type of issue are you experiencing?",
            3,
            ui_options(ISSUE_TYPES)
        )

    # Step 3: Issue Type
    if step == 3:
        if msg not in ISSUE_TYPES:
            return ("Please choose one of the options:", 3, ui_options(ISSUE_TYPES))

        data["issue_type"] = msg

        if msg == "Other":
            session["step"] = 4
            return (
                "Please describe the issue type briefly.",
                4,
                ui_text()
            )

        session["step"] = 5
        return (
            "How urgent is this issue?",
            5,
            ui_options(URGENCY_LEVELS)
        )

    # Step 4: Custom issue
    if step == 4:
        data["issue_type"] = msg
        session["step"] = 5
        return (
            "How urgent is this issue?",
            5,
            ui_options(URGENCY_LEVELS)
        )

    # Step 5: Urgency
    if step == 5:
        if msg not in URGENCY_LEVELS:
            return ("Please choose one of the options:", 5, ui_options(URGENCY_LEVELS))

        data["urgency"] = msg
        session["step"] = 6
        return (
            "Please describe the problem in detail.",
            6,
            ui_text()
        )

    # Step 6: Description
    if step == 6:
        data["description"] = msg
        session["step"] = 7
        return (
            "You may upload photos (optional). "
            "After upload, paste the upload JSON here or type 'skip'.",
            7,
            ui_file_upload(endpoint="/upload", multiple=True)
        )

    # Step 7: Photos
    if step == 7:
        if msg.lower() == "skip":
            data["files"] = []
            session["step"] = 8
            return (
                "When are you available for access? (Example: Weekdays 9–5)",
                8,
                ui_text()
            )

        try:
            parsed = json.loads(msg)
            data["files"] = parsed.get("files", [])
            data["documents_raw"] = msg
        except Exception:
            data["files"] = []
            data["documents_raw"] = msg

        session["step"] = 8
        return (
            "When are you available for access? (Example: Weekdays 9–5)",
            8,
            ui_text()
        )

    # Step 8: Availability
    if step == 8:
        data["availability"] = msg
        session["step"] = 9
        return (
            "Please provide your contact details:\nName | Email | Phone",
            9,
            ui_contact_form()
        )

    # Step 9: Contact
    if step == 9:
        parts = [p.strip() for p in msg.split("|")]
        if len(parts) < 3:
            return (
                "Please send details exactly like this:\nName | Email | Phone",
                9,
                ui_contact_form()
            )

        data["name"], data["email"], data["phone"] = parts[0], parts[1], parts[2]

        session["step"] = 10
        summary = (
            f"Property: {data.get('property')}\n"
            f"Issue Type: {data.get('issue_type')}\n"
            f"Urgency: {data.get('urgency')}\n"
            f"Description: {data.get('description')}\n"
            f"Availability: {data.get('availability')}\n"
            f"Tenant: {data.get('name')} | {data.get('email')} | {data.get('phone')}"
        )
        data["summary"] = summary

        return (
            "Please confirm your maintenance request. Type 'confirm' to submit:\n\n"
            + summary,
            10,
            ui_confirmation()
        )

    # Step 10: Confirm
    if step == 10:
        if msg.lower() != "confirm":
            return (
                "Please type 'confirm' to submit your request.\n\n"
                + data.get("summary", ""),
                10,
                ui_confirmation()
            )

        files = data.get("files", []) or []

        if files:
            files_html = "<br>".join([
                f'• <a href="{PUBLIC_BASE_URL}{f.get("url","")}">{f.get("original_name","file")}</a>'
                for f in files if f.get("url")
            ])
        else:
            files_html = "-"

        send_team_email(
            subject="New Maintenance Request",
            html_content=f"""
            <b>Bot:</b> Maintenance & Repair Request<br>
            <b>Property:</b> {data.get('property')}<br>
            <b>Issue Type:</b> {data.get('issue_type')}<br>
            <b>Urgency:</b> {data.get('urgency')}<br>
            <b>Description:</b> {data.get('description')}<br>
            <b>Availability:</b> {data.get('availability')}<br>
            <hr>
            <b>Name:</b> {data.get('name')}<br>
            <b>Email:</b> {data.get('email')}<br>
            <b>Phone:</b> {data.get('phone')}<br>
            <hr>
            <b>Photos:</b><br>
            {files_html}
            """
        )
        send_user_ack_email(
            user_email=data.get("email"),
            user_name=data.get("name"),
            context="Maintenance Request"
        )

        session["step"] = 11
        return (
            "✅ Your maintenance request has been submitted. Our team will contact you shortly.",
            11,
            ui_done()
        )

    return ("Session completed.", None, ui_done())