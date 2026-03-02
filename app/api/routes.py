from fastapi import APIRouter, UploadFile, File
from typing import Annotated
from typing import List
import os
import uuid

from app.api.schemas import ChatRequest, ChatResponse
from app.store.session_store import get_session
from app.bots.registry import get_handler

router = APIRouter()
UPLOAD_DIR = "uploads"

MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "10"))
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

@router.post("/upload")

async def upload_files(
    files: Annotated[list[UploadFile], File(...)]
):
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    saved = []
    allowed = {"application/pdf", "image/jpeg", "image/png"}

    for f in files:
        if f.content_type not in allowed:
            return {"ok": False, "error": f"Unsupported file type: {f.content_type}"}

        ext = os.path.splitext(f.filename)[1] or ""
        safe_name = f"{uuid.uuid4().hex}{ext}"
        path = os.path.join(UPLOAD_DIR, safe_name)

        content = await f.read()
        if len(content) > MAX_FILE_SIZE_BYTES:
            return {
                "ok": False,
                "error": f"File too large: {f.filename}. Max {MAX_FILE_SIZE_MB}MB allowed."
            }
        with open(path, "wb") as out:
            out.write(content)

        saved.append({
            "original_name": f.filename,
            "stored_name": safe_name,
            "url": f"/uploads/{safe_name}"
        })

    return {"ok": True, "files": saved}


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest):
    session = get_session(payload.bot_id, payload.session_id)

    handler = get_handler(payload.bot_id)
    if not handler:
        return ChatResponse(
            reply="Bot not found.",
            next_step=None,
            ui_hints={"type": "done"}
        )

    reply, step, ui = handler(payload.message, session)
    return ChatResponse(reply=reply, next_step=step, ui_hints=ui)