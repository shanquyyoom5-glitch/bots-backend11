import json
from app.bots.base import ui_text, ui_contact_form, ui_options, ui_file_upload, ui_confirmation, ui_done
from app.services.email_service import send_team_email, send_user_ack_email
from app.core.config import PUBLIC_BASE_URL

EMPLOYMENT = [
    "Employed (Full-time)",
    "Employed (Part-time)",
    "Self-employed",
    "Student",
    "Unemployed",
    "Other",
]

DOC_ACCEPT = [".pdf", ".jpg", ".jpeg", ".png"]

def handle(message: str, session: dict):
    step = session["step"]
    data = session["data"]
    msg = (message or "").strip()

    # Step 1: Start
    if step == 1:
        session["step"] = 2
        return (
            "Hi! I’ll help you with a rental application. First, please share your details:\nName | Email | Phone",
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
        return ("What property are you applying for? (address or listing link/reference)", 3, ui_text())

    # Step 3: Property
    if step == 3:
        data["property"] = msg
        session["step"] = 4
        return ("What is your employment status?", 4, ui_options(EMPLOYMENT))

    # Step 4: Employment
    if step == 4:
        if msg not in EMPLOYMENT:
            return ("Please choose one of the options:", 4, ui_options(EMPLOYMENT))
        data["employment"] = msg
        session["step"] = 5
        return ("Approx monthly income (rough is fine):", 5, ui_text())

    # Step 5: Income
    if step == 5:
        data["income"] = msg
        session["step"] = 6
        return ("How many people will live in the property? (adults + children)", 6, ui_text())

    # Step 6: Occupants
    if step == 6:
        data["occupants"] = msg
        session["step"] = 7
        return ("Please provide a reference (Name | Relationship | Phone/Email)", 7, ui_text())

    # Step 7: Reference
    if step == 7:
        data["reference"] = msg
        session["step"] = 8
        return (
            "Please upload required documents (ID, payslips, bank statement, etc.). "
            "After upload, paste the upload response here (JSON) or type 'skip'.",
            8,
            ui_file_upload(endpoint="/upload", accept=DOC_ACCEPT, multiple=True)
        )

    # Step 8: Documents (expect JSON from upload)
    if step == 8:
        if msg.lower() == "skip":
            data["files"] = []
            session["step"] = 9
            return ("Type 'confirm' to submit your rental application.", 9, ui_confirmation())

        try:
            parsed = json.loads(msg)
            data["files"] = parsed.get("files", [])
            data["documents_raw"] = msg
        except Exception:
            data["files"] = []
            data["documents_raw"] = msg

        session["step"] = 9
        return ("Type 'confirm' to submit your rental application.", 9, ui_confirmation())

    # Step 9: Confirm + send email
    if step == 9:
        if msg.lower() != "confirm":
            return ("Please type 'confirm' to submit.", 9, ui_confirmation())

        files = data.get("files", []) or []
        if files:
            files_html = "<br>".join([
                f'• <a href="{PUBLIC_BASE_URL}{f.get("url","")}">{f.get("original_name","file")}</a>'
                for f in files if f.get("url")
            ])
        else:
            files_html = data.get("documents_raw", "-")

        send_team_email(
            subject="New Rental Application",
            html_content=f"""
            <b>Bot:</b> Rental Application Assistant<br>
            <b>Property:</b> {data.get('property')}<br>
            <b>Name:</b> {data.get('name')}<br>
            <b>Email:</b> {data.get('email')}<br>
            <b>Phone:</b> {data.get('phone')}<br>
            <b>Employment:</b> {data.get('employment')}<br>
            <b>Monthly Income:</b> {data.get('income')}<br>
            <b>Occupants:</b> {data.get('occupants')}<br>
            <b>Reference:</b> {data.get('reference')}<br>
            <hr>
            <b>Uploaded Documents:</b><br>
            {files_html}
            """
        )
        send_user_ack_email(
            user_email=data.get("email"),
            user_name=data.get("name"),
            context="Rental Application"
        )

        session["step"] = 10
        return ("✅ Thanks! Your rental application has been submitted.", 10, ui_done())

    return ("Session completed.", None, ui_done())