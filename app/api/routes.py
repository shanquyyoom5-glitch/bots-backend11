from fastapi import APIRouter, UploadFile, File
from typing import Annotated
from typing import List
import os
import uuid

from app.api.schemas import ChatRequest, ChatResponse
from app.store.session_store import get_session
from app.bots.registry import get_handler
from fastapi.responses import HTMLResponse
from fastapi import Response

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

EMBED_HTML = r"""
<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <title>Bot Embed</title>
  <style>
  html, body { height: 100%; margin: 0; background:#0b0b0b; }
  body { overflow: hidden; }

  .wrap { width: 100%; max-width: 100%; margin: 0; padding: 0; }

  .card {
    border:1px solid rgba(255,255,255,0.10);
    border-radius:20px;
    overflow:hidden;
    background:#0b0b0b;
    box-shadow:0 20px 60px rgba(0,0,0,0.6);

    /* ✅ iOS height fix */
    min-height: 100vh;
    height: 100vh;
    height: 100dvh;            /* modern mobile browsers */
    display:flex;
    flex-direction:column;
  }

  .header {
    display:flex;align-items:center;justify-content:space-between;
    padding:14px 16px;background:#000;
  }
  .title { color:#f0d7a1;font-weight:600;font-size:16px; }
  .sub { color:rgba(255,255,255,0.6);font-size:12px;margin-top:2px; }

  .messages {
    flex:1;
    overflow:auto;
    -webkit-overflow-scrolling: touch;
    padding:16px;
    display:flex;
    flex-direction:column;
    gap:12px;
  }

  .bubble {
    max-width:75%;
    padding:12px 14px;
    border-radius:16px;
    white-space:pre-wrap;
    word-break:break-word;
    color:#fff;
    background:rgba(255,255,255,0.05);
  }
  .user {
    align-self:flex-end;
    background:rgba(176,141,87,0.25);
    border:1px solid rgba(240,215,161,0.35);
  }
  .bot { align-self:flex-start; }

  .typing {
    align-self:flex-start;
    max-width:75%;
    padding:12px 14px;
    border-radius:16px;
    background:rgba(255,255,255,0.05);
    color:rgba(255,255,255,0.7);
    font-style:italic;
  }

  .inputbar {
    padding:14px;
    border-top:1px solid rgba(255,255,255,0.08);
    display:flex;
    gap:10px;
    background:#050505;
  }
  input {
    flex:1;
    background:#111;
    border:1px solid rgba(255,255,255,0.12);
    color:#fff;
    border-radius:14px;
    padding:12px 12px;
    outline:none;
    font-size:15px;
    min-width:0;
  }
  .sendbtn {
    background:linear-gradient(135deg,#b08d57,#f0d7a1);
    border:none;color:#000;font-weight:600;
    border-radius:14px;padding:12px 16px;
    cursor:pointer;font-size:14px;
    white-space:nowrap;
  }

  .opt-wrap { display:flex;flex-wrap:wrap;gap:10px;margin-top:6px;align-self:flex-start;max-width:75%; }
  .opt-btn {
    cursor:pointer;border-radius:999px;padding:10px 14px;
    border:1px solid rgba(240,215,161,0.35);
    background:rgba(176,141,87,0.18);color:#fff;font-size:14px;
  }

  .form {
    align-self:flex-start;
    max-width:75%;
    display:grid;
    grid-template-columns:1fr;
    gap:10px;
    padding:12px;
    border-radius:14px;
    border:1px solid rgba(255,255,255,0.10);
    background:rgba(255,255,255,0.03);
  }
  .form .submit {
    cursor:pointer;
    border-radius:12px;
    padding:12px 14px;
    border:1px solid rgba(240,215,161,0.35);
    background:rgba(176,141,87,0.18);
    color:#fff;
    font-size:14px;
    font-weight:600;
  }

  @media (max-width: 520px){
    .header{ padding:12px; }
    .messages{ padding:12px; }
    .inputbar{ padding:12px; }
    .card{ border-radius:14px; }
  }
</style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <div class="header">
        <div>
          <div class="title">Mortgage Pre-Qualification Assistant</div>
          <div class="sub">Embedded on website</div>
        </div>
        <button id="newBtn" class="sendbtn" style="background:transparent;border:1px solid rgba(240,215,161,0.35);color:#f0d7a1;">New</button>
      </div>

      <div id="messages" class="messages">
        <div class="bubble bot">Welcome! How can I help today?</div>
      </div>

      <div class="inputbar">
        <input id="input" placeholder="Type your message..." />
        <button id="send" class="sendbtn">Send</button>
      </div>
    </div>
  </div>

<script>
(function(){
  const API_BASE = "https://bots-realestate.onrender.com";
  const BOT_ID = "__BOT_ID__";
  let sessionId = Date.now().toString();

  const $messages = document.getElementById("messages");
  const $input = document.getElementById("input");
  const $send = document.getElementById("send");
  const $new = document.getElementById("newBtn");

  function addBubble(text, who){
    const div = document.createElement("div");
    div.className = "bubble " + (who === "user" ? "user" : "bot");
    div.textContent = text;
    $messages.appendChild(div);
    $messages.scrollTop = $messages.scrollHeight;
  }

  function showTyping(){
    hideTyping();
    const div = document.createElement("div");
    div.id = "typing";
    div.className = "typing";
    div.textContent = "Typing…";
    $messages.appendChild(div);
    $messages.scrollTop = $messages.scrollHeight;
  }

  function hideTyping(){
    const t = document.getElementById("typing");
    if(t) t.remove();
  }

  function clearUI(){
    const opt = document.getElementById("optWrap");
    if(opt) opt.remove();
    const form = document.getElementById("contactForm");
    if(form) form.remove();
  }

  function renderOptions(ui){
    if(!ui || ui.type !== "options") return;
    const opts = Array.isArray(ui.options) ? ui.options : [];
    if(!opts.length) return;

    const wrap = document.createElement("div");
    wrap.id = "optWrap";
    wrap.className = "opt-wrap";

    opts.forEach(opt => {
      const label = (typeof opt === "string") ? opt : (opt.label || opt.title || opt.text || opt.value || "");
      const value = (typeof opt === "string") ? opt : (opt.value || opt.label || opt.title || opt.text || "");
      if(!label) return;

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "opt-btn";
      btn.textContent = label;
      btn.addEventListener("click", () => {
        $input.value = value;
        sendMessage();
      });
      wrap.appendChild(btn);
    });

    $messages.appendChild(wrap);
    $messages.scrollTop = $messages.scrollHeight;
  }

  function renderContactForm(ui){
    if(!ui || ui.type !== "contact_form") return;

    const wrap = document.createElement("div");
    wrap.id = "contactForm";
    wrap.className = "form";

    const makeInput = (ph, type="text") => {
      const i = document.createElement("input");
      i.type = type;
      i.placeholder = ph;
      return i;
    };

    const name = makeInput("Full Name");
    const email = makeInput("Email", "email");
    const phone = makeInput("Phone", "tel");

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "submit";
    btn.textContent = "Submit";

    btn.addEventListener("click", () => {
      const n = (name.value||"").trim();
      const e = (email.value||"").trim();
      const p = (phone.value||"").trim();
      if(!n || !e || !p){
        addBubble("Please fill Name, Email, and Phone.", "bot");
        return;
      }
      $input.value = n + " | " + e + " | " + p;
      wrap.remove();
      sendMessage();
    });

    wrap.appendChild(name);
    wrap.appendChild(email);
    wrap.appendChild(phone);
    wrap.appendChild(btn);

    $messages.appendChild(wrap);
    $messages.scrollTop = $messages.scrollHeight;
  }

  async function sendMessage(){
    const text = ($input.value || "").trim();
    if(!text) return;

    clearUI();
    addBubble(text, "user");
    $input.value = "";
    showTyping();

    try{
      const res = await fetch(API_BASE + "/chat", {
        method: "POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({ bot_id: BOT_ID, session_id: sessionId, message: text })
      });

      const data = await res.json();
      hideTyping();

      addBubble((data.reply || data.message || "No response."), "bot");

      const ui = data.ui_hints || null;
      renderOptions(ui);
      renderContactForm(ui);

    }catch(e){
      hideTyping();
      addBubble("Connection error. Please try again.", "bot");
    }
  }

  $send.addEventListener("click", sendMessage);
  $input.addEventListener("keydown", (e)=>{ if(e.key === "Enter") sendMessage(); });

  $new.addEventListener("click", ()=>{
    sessionId = Date.now().toString();
    $messages.innerHTML = "";
    addBubble("Welcome! How can I help today?", "bot");
  });
})();
</script>

</body>
</html>
"""

@router.get("/embed/{bot_id}", response_class=HTMLResponse)
def embed_bot(bot_id: str, response: Response):
    # ✅ allow iframe embedding everywhere (mobile safe)
    response.headers["X-Frame-Options"] = "ALLOWALL"
    response.headers["Content-Security-Policy"] = "frame-ancestors *"

    allowed = {
        "mortgage_prequal",
        "offer_builder",
        "rental_application",
        "maintenance_request",
        "open_house_checkin",
        "neighborhood_guide",
        "cma_assistant",
        "transaction_status",
        "document_checklist",
        "lead_nurture",
    }
    if bot_id not in allowed:
        return HTMLResponse("<h3>Bot not found</h3>", status_code=404)

    return HTMLResponse(EMBED_HTML.replace("__BOT_ID__", bot_id))