from app.bots.base import (
    ui_options, ui_text, ui_contact_form, ui_done
)
from app.services.email_service import send_team_email, send_user_ack_email

INCOME_RANGES = [
    "Under £25k",
    "£25k–£40k",
    "£40k–£60k",
    "£60k–£90k",
    "£90k+",
]

DEPOSIT_RANGES = [
    "Under £10k",
    "£10k–£25k",
    "£25k–£50k",
    "£50k–£100k",
    "£100k+",
]

EMPLOYMENT_TYPES = [
    "Employed (Full-time)",
    "Employed (Part-time)",
    "Self-employed",
    "Contractor",
    "Student",
    "Other",
]

MONTHLY_DEBTS = [
    "None / £0",
    "Under £200",
    "£200–£500",
    "£500–£1,000",
    "£1,000+",
]

def _calc_affordability_band(income_choice: str, deposit_choice: str, debts_choice: str):
    """
    Super rough, non-advisory estimate just to pre-qualify leads.
    We convert ranges to simple points and produce a band label.
    """
    income_points = {
        "Under £25k": 1,
        "£25k–£40k": 2,
        "£40k–£60k": 3,
        "£60k–£90k": 4,
        "£90k+": 5,
    }.get(income_choice, 2)

    deposit_points = {
        "Under £10k": 1,
        "£10k–£25k": 2,
        "£25k–£50k": 3,
        "£50k–£100k": 4,
        "£100k+": 5,
    }.get(deposit_choice, 2)

    debt_penalty = {
        "None / £0": 0,
        "Under £200": 1,
        "£200–£500": 2,
        "£500–£1,000": 3,
        "£1,000+": 4,
    }.get(debts_choice, 1)

    score = income_points + deposit_points - debt_penalty

    if score <= 3:
        return "Low affordability (may need lower budget / bigger deposit)"
    if score <= 6:
        return "Moderate affordability (possible with the right product)"
    return "Strong affordability (good pre-qualification signal)"

def handle(message: str, session: dict):
    step = session["step"]
    data = session["data"]
    msg = message.strip()

    # Step 1: Greeting
    if step == 1:
        session["step"] = 2
        return (
            "Hi! I can help with a quick mortgage/finance pre-qualification. "
            "This is a general estimate (not financial advice). "
            "First, what’s your annual income range?",
            2,
            ui_options(INCOME_RANGES)
        )

    # Step 2: Income range
    if step == 2:
        if msg not in INCOME_RANGES:
            return ("Please choose one of the options:", 2, ui_options(INCOME_RANGES))
        data["income_range"] = msg
        session["step"] = 3
        return (
            "Great — what’s your deposit amount range?",
            3,
            ui_options(DEPOSIT_RANGES)
        )

    # Step 3: Deposit range
    if step == 3:
        if msg not in DEPOSIT_RANGES:
            return ("Please choose one of the options:", 3, ui_options(DEPOSIT_RANGES))
        data["deposit_range"] = msg
        session["step"] = 4
        return (
            "What’s your employment type?",
            4,
            ui_options(EMPLOYMENT_TYPES)
        )

    # Step 4: Employment type
    if step == 4:
        if msg not in EMPLOYMENT_TYPES:
            return ("Please choose one of the options:", 4, ui_options(EMPLOYMENT_TYPES))
        data["employment_type"] = msg
        session["step"] = 5
        return (
            "Approx monthly debt payments (credit cards/loans/car finance etc.)?",
            5,
            ui_options(MONTHLY_DEBTS)
        )

    # Step 5: Debts
    if step == 5:
        if msg not in MONTHLY_DEBTS:
            return ("Please choose one of the options:", 5, ui_options(MONTHLY_DEBTS))
        data["monthly_debts"] = msg
        session["step"] = 6
        return (
            "What property price/budget are you aiming for? (Example: £250k or £200k–£280k)",
            6,
            ui_text()
        )

    # Step 6: Budget text
    if step == 6:
        data["target_budget"] = msg
        band = _calc_affordability_band(
            data.get("income_range", ""),
            data.get("deposit_range", ""),
            data.get("monthly_debts", ""),
        )
        data["affordability_band"] = band

        session["step"] = 7
        return (
            f"Thanks! Preliminary result: **{band}**.\n\n"
            "Please share your contact details (Name | Email | Phone) so an agent can follow up:",
            7,
            ui_contact_form()
        )

    # Step 7: Contact + email to team
    if step == 7:
        parts = [p.strip() for p in msg.split("|")]
        if len(parts) < 3:
            return (
                "Please send details exactly like this:\nName | Email | Phone",
                7,
                ui_contact_form()
            )

        data["name"], data["email"], data["phone"] = parts[0], parts[1], parts[2]

        send_team_email(
            subject="New Mortgage / Finance Pre-Qualification Lead",
            html_content=f"""
            <b>Bot:</b> Mortgage / Finance Pre-Qualification<br>
            <b>Income Range:</b> {data.get('income_range')}<br>
            <b>Deposit Range:</b> {data.get('deposit_range')}<br>
            <b>Employment:</b> {data.get('employment_type')}<br>
            <b>Monthly Debts:</b> {data.get('monthly_debts')}<br>
            <b>Target Budget:</b> {data.get('target_budget')}<br>
            <b>Preliminary Band:</b> {data.get('affordability_band')}<br>
            <hr>
            <b>Name:</b> {data.get('name')}<br>
            <b>Email:</b> {data.get('email')}<br>
            <b>Phone:</b> {data.get('phone')}<br>
            """
        )
        send_user_ack_email(
            user_email=data.get("email"),
            user_name=data.get("name"),
            context="Mortgage / Finance Pre-Qualification"
        )

        session["step"] = 8
        return (
            "✅ Thanks! Your details have been received. An agent will contact you shortly.",
            8,
            ui_done()
        )

    return ("Session completed.", None, ui_done())