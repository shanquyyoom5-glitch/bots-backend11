from app.bots.base import ui_text, ui_contact_form, ui_done
from app.services.email_service import send_team_email, send_user_ack_email

# Sample status stages (temporary static demo)
SAMPLE_STATUSES = {
    "TX1001": "Offer accepted – awaiting survey scheduling.",
    "TX1002": "Survey completed – mortgage approval pending.",
    "TX1003": "Mortgage approved – legal documentation in progress.",
    "TX1004": "Contracts exchanged – completion scheduled.",
}

def handle(message: str, session: dict):
    step = session["step"]
    data = session["data"]
    msg = (message or "").strip()

    # Step 1
    if step == 1:
        session["step"] = 2
        return (
            "Hi! I can check your transaction status.\n"
            "Please provide:\nName | Email | Transaction ID",
            2,
            ui_contact_form()
        )

    # Step 2
    if step == 2:
        parts = [p.strip() for p in msg.split("|")]
        if len(parts) < 3:
            return ("Please send: Name | Email | Transaction ID", 2, ui_contact_form())

        data["name"], data["email"], data["tx_id"] = parts[0], parts[1], parts[2]

        status = SAMPLE_STATUSES.get(data["tx_id"], "Transaction found – currently in progress. Our team will update you shortly.")

        send_team_email(
            subject="Transaction Status Request",
            html_content=f"""
            <b>Bot:</b> Transaction Status Tracker<br>
            <b>Name:</b> {data.get('name')}<br>
            <b>Email:</b> {data.get('email')}<br>
            <b>Transaction ID:</b> {data.get('tx_id')}<br>
            """
        )
        send_user_ack_email(
            user_email=data.get("email"),
            user_name=data.get("name"),
            context="Transaction Status Request"
        )

        session["step"] = 3
        return (f"✅ Status for {data['tx_id']}:\n{status}", 3, ui_done())

    return ("Session completed.", None, ui_done())