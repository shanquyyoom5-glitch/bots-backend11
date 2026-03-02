from app.bots import (
    mortgage_prequal,
    offer_builder,
    rental_application,
    maintenance_request,
    open_house_checkin,
    neighborhood_guide,
    cma_assistant,
    transaction_status,
    document_checklist,
    lead_nurture,
)

BOTS = {
    "mortgage_prequal": mortgage_prequal.handle,
    "offer_builder": offer_builder.handle,
    "rental_application": rental_application.handle,
    "maintenance_request": maintenance_request.handle,
    "open_house_checkin": open_house_checkin.handle,
    "neighborhood_guide": neighborhood_guide.handle,
    "cma_assistant": cma_assistant.handle,
    "transaction_status": transaction_status.handle,
    "document_checklist": document_checklist.handle,
    "lead_nurture": lead_nurture.handle,
}

def get_handler(bot_id: str):
    return BOTS.get(bot_id)