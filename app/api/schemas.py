from pydantic import BaseModel
from typing import Optional, Dict, Any

class ChatRequest(BaseModel):
    bot_id: str
    session_id: str
    message: str

class ChatResponse(BaseModel):
    reply: str
    next_step: Optional[int] = None
    ui_hints: Optional[Dict[str, Any]] = None