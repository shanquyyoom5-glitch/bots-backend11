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

# ✅ SAME DESIGN AS YOUR WORDPRESS CODE (WITH HISTORY)
EMBED_HTML = r"""
<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <title>Bot Embed</title>
  <style>
  *{ box-sizing:border-box; }
  html,body{ height:100%; width:100%; margin:0; }
  body{ background:#0b0b0b; overflow:hidden; }

  /* page wrapper full height */
  .ga-page{
    height:100dvh;            /* mobile safe height */
    height:100vh;
    overflow:hidden;
    padding:18px;
  }

  /* main card fixed height, flex column */
  .ga-card{
    max-width:900px;
    margin:0 auto;
    height: min(760px, 100dvh);  /* ✅ FIXED CARD HEIGHT */
    height: min(760px, 100vh);
    border:1px solid rgba(255,255,255,0.10);
    border-radius:20px;
    overflow:hidden;
    background:#0b0b0b;
    box-shadow:0 20px 60px rgba(0,0,0,0.6);
    display:flex;              /* ✅ important */
    flex-direction:column;     /* ✅ important */
    position:relative;
  }

  /* header fixed */
  .ga-header{
    flex:0 0 auto;
    display:flex;
    align-items:center;
    justify-content:space-between;
    padding:18px 22px;
    background:#000;
  }

  /* messages takes remaining height + scroll */
  #ga-messages{
    flex:1 1 auto;                 /* ✅ fill remaining space */
    overflow:auto !important;       /* ✅ scroll here */
    -webkit-overflow-scrolling:touch;
    padding:20px;
    display:flex;
    flex-direction:column;
    gap:14px;
    min-height:0;                   /* ✅ CRITICAL for flex scroll */
  }

  /* input bar fixed bottom */
  .ga-inputbar{
    flex:0 0 auto;
    padding:18px;
    border-top:1px solid rgba(255,255,255,0.08);
    display:flex;
    gap:14px;
    background:#050505;
    padding-bottom: calc(18px + env(safe-area-inset-bottom)); /* ✅ iPhone */
  }

  /* contact form sizing (break fix) */
  #ga-contact-wrap{
    width:min(420px, 92%) !important;
    max-width:92% !important;
  }
  #ga-contact-wrap input{
    width:100% !important;
  }

  @media (max-width:520px){
    .ga-page{ padding:10px; }
    .ga-card{ height: 100dvh; height:100vh; border-radius:14px; }
    .ga-header{ padding:12px; }
    #ga-messages{ padding:12px; }
    .ga-inputbar{ padding:12px; padding-bottom: calc(12px + env(safe-area-inset-bottom)); }
  }
</style>
</head>
<body style="margin:0;background:#0b0b0b;">
<div class="ga-page">
  <div class="ga-card">

   <!-- HEADER -->
<div class="ga-header">
  <div style="display:flex;gap:12px;align-items:center;">

    <button id="ga-history-btn"
      style="width:42px;height:42px;border-radius:12px;
             background:linear-gradient(135deg,#b08d57,#f0d7a1);
             border:none;color:#000;cursor:pointer;font-size:18px;line-height:1;font-weight:700;">
      ☰
    </button>

    <div>
      <div style="color:#f0d7a1;font-weight:600;font-size:18px;">
           __BOT_TITLE__
       </div>
       <div style="color:rgba(255,255,255,0.6);font-size:13px;">
          __BOT_SUB__
</div>
    </div>

  </div>

  <button id="ga-new"
    style="background:transparent;border:1px solid rgba(240,215,161,0.4);
           color:#f0d7a1;border-radius:12px;padding:8px 14px;cursor:pointer;">
    New
  </button>
</div>

    <!-- MESSAGES -->
    <div id="ga-messages"
         style="overflow:auto;padding:20px;display:flex;flex-direction:column;gap:14px;-webkit-overflow-scrolling:touch;">
      <div style="align-self:flex-start;max-width:70%;padding:12px 16px;border-radius:16px;background:rgba(255,255,255,0.05);color:#fff;">
        Welcome! How can I help today?
      </div>
    </div>

    <!-- INPUT -->
    <div class="ga-inputbar">
      <input id="ga-input" type="text" placeholder="Type your message..."
        style="flex:1;background:#111;border:1px solid rgba(255,255,255,0.12);color:#fff;border-radius:14px;padding:14px 16px;outline:none;font-size:15px;min-width:0;" />
      <button id="ga-send"
        style="background:linear-gradient(135deg,#b08d57,#f0d7a1);border:none;color:#000;font-weight:600;border-radius:14px;padding:14px 20px;cursor:pointer;font-size:15px;white-space:nowrap;">
        Send
      </button>
    </div>

    <!-- HISTORY DROPDOWN -->
    <div id="ga-history-panel"
      style="position:absolute;top:70px;left:18px;width:320px;max-width:90vw;display:none;z-index:9999;
             border:1px solid rgba(255,255,255,0.12);border-radius:16px;background:#0b0b0b;
             box-shadow:0 20px 60px rgba(0,0,0,0.7);overflow:hidden;">
      <div style="padding:12px 12px;background:#000;display:flex;align-items:center;justify-content:space-between;">
        <div style="color:#f0d7a1;font-weight:600;">Saved Chats</div>
        <button id="ga-history-close"
          style="background:transparent;border:1px solid rgba(255,255,255,0.12);color:#fff;border-radius:12px;padding:6px 10px;cursor:pointer;">
          ✕
        </button>
      </div>

      <div id="ga-history-list" style="max-height:340px;overflow:auto;padding:10px;display:flex;flex-direction:column;gap:10px;"></div>

      <div style="padding:10px 12px;border-top:1px solid rgba(255,255,255,0.08);display:flex;gap:10px;align-items:center;justify-content:space-between;">
        <div style="color:rgba(255,255,255,0.55);font-size:12px;">Saved on this browser</div>
        <button id="ga-history-new"
          style="background:transparent;border:1px solid rgba(240,215,161,0.35);color:#f0d7a1;border-radius:12px;padding:6px 10px;cursor:pointer;font-size:13px;">
          New Chat
        </button>
      </div>
    </div>

  </div>
</div>

<script>
(function(){
  const API_BASE = "https://bots-realestate.onrender.com";
  const BOT_ID   = "__BOT_ID__";

  const STORE_KEY  = "ga_sessions_" + BOT_ID;
  const ACTIVE_KEY = "ga_active_" + BOT_ID;

  const $messages = document.getElementById("ga-messages");
  const $input    = document.getElementById("ga-input");
  const $send     = document.getElementById("ga-send");
  const $new      = document.getElementById("ga-new");

  const $historyBtn   = document.getElementById("ga-history-btn");
  const $historyPanel = document.getElementById("ga-history-panel");
  const $historyClose = document.getElementById("ga-history-close");
  const $historyList  = document.getElementById("ga-history-list");
  const $historyNew   = document.getElementById("ga-history-new");

  let sessionId = null;
  let chat = [];

  function nowId(){ return Date.now().toString(); }

  function loadAll(){
    try{ return JSON.parse(localStorage.getItem(STORE_KEY) || "[]"); }
    catch(e){ return []; }
  }
  function saveAll(list){ localStorage.setItem(STORE_KEY, JSON.stringify(list)); }
  function getActive(){ return localStorage.getItem(ACTIVE_KEY); }
  function setActive(id){ sessionId = id; localStorage.setItem(ACTIVE_KEY, id); }

  function lastTitle(msgs){
    const lastUser = [...msgs].reverse().find(m => m.who === "user" && m.text);
    const t = (lastUser && lastUser.text) ? lastUser.text : "New chat";
    return t.length > 26 ? t.slice(0,26) + "…" : t;
  }

  function upsertSession(id, msgs){
    const all = loadAll();
    const item = { id, updatedAt: Date.now(), title: lastTitle(msgs), messages: msgs };
    const idx = all.findIndex(s => s.id === id);
    if(idx >= 0) all[idx] = item; else all.unshift(item);
    all.sort((a,b)=>(b.updatedAt||0)-(a.updatedAt||0));
    saveAll(all);
    renderHistory();
  }

  function deleteSession(id){
    const all = loadAll().filter(s => s.id !== id);
    saveAll(all);
    if(getActive() === id){
      localStorage.removeItem(ACTIVE_KEY);
      if(all[0]) openSession(all[0].id);
      else startNewSession();
    } else {
      renderHistory();
    }
  }

  function openSession(id){
    const all = loadAll();
    const s = all.find(x=>x.id===id);
    if(!s){ startNewSession(); return; }
    setActive(id);
    chat = Array.isArray(s.messages) ? s.messages : [];
    renderChat();
    renderHistory();
  }

  function startNewSession(){
    const id = nowId();
    setActive(id);
    chat = [{who:"bot", text:"Welcome! How can I help today?"}];
    upsertSession(id, chat);
    renderChat();
    renderHistory();
  }

  function addBubble(text, who){
    const div = document.createElement("div");
    div.style.maxWidth = "70%";
    div.style.padding = "12px 16px";
    div.style.borderRadius = "16px";
    div.style.whiteSpace = "pre-wrap";
    div.style.wordBreak = "break-word";

    if(who === "user"){
      div.style.alignSelf = "flex-end";
      div.style.background = "rgba(176,141,87,0.25)";
      div.style.border = "1px solid rgba(240,215,161,0.35)";
      div.style.color = "#fff";
    } else {
      div.style.alignSelf = "flex-start";
      div.style.background = "rgba(255,255,255,0.05)";
      div.style.color = "#fff";
    }

    div.textContent = text;
    $messages.appendChild(div);
    $messages.scrollTop = $messages.scrollHeight;
  }

  function renderChat(){
    $messages.innerHTML = "";
    chat.forEach(m => addBubble(m.text, m.who));
  }

  function showTyping(){
    hideTyping();
    const div = document.createElement("div");
    div.id = "ga-typing";
    div.style.alignSelf = "flex-start";
    div.style.maxWidth = "70%";
    div.style.padding = "12px 16px";
    div.style.borderRadius = "16px";
    div.style.background = "rgba(255,255,255,0.05)";
    div.style.color = "rgba(255,255,255,0.7)";
    div.style.fontStyle = "italic";
    div.textContent = "Typing…";
    $messages.appendChild(div);
    $messages.scrollTop = $messages.scrollHeight;
  }
  function hideTyping(){
    const t = document.getElementById("ga-typing");
    if(t) t.remove();
  }

  function normalizeOptions(raw){
    if(!raw) return [];
    if(Array.isArray(raw)) return raw;
    if(typeof raw === "object"){
      const arr = raw.options || raw.items || raw.choices || raw.buttons || raw.quick_replies || raw.suggestions || raw.data;
      return Array.isArray(arr) ? arr : [];
    }
    return [];
  }

  function renderOptions(ui){
    if(!ui || ui.type !== "options") return;
    const options = normalizeOptions(ui.options || []);
    if(!options.length) return;

    const old = document.getElementById("ga-options-wrap");
    if(old) old.remove();

    const wrap = document.createElement("div");
    wrap.id = "ga-options-wrap";
    wrap.style.display = "flex";
    wrap.style.flexWrap = "wrap";
    wrap.style.gap = "10px";
    wrap.style.marginTop = "6px";
    wrap.style.alignSelf = "flex-start";
    wrap.style.maxWidth = "70%";

    options.forEach(opt => {
      const label = (typeof opt === "string") ? opt : (opt.label || opt.title || opt.text || opt.value || "");
      const value = (typeof opt === "string") ? opt : (opt.value || opt.label || opt.title || opt.text || "");
      if(!label) return;

      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = label;
      btn.style.cursor = "pointer";
      btn.style.borderRadius = "999px";
      btn.style.padding = "10px 14px";
      btn.style.border = "1px solid rgba(240,215,161,0.35)";
      btn.style.background = "rgba(176,141,87,0.18)";
      btn.style.color = "#fff";
      btn.style.fontSize = "14px";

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
    if(document.getElementById("ga-contact-wrap")) return;

    const wrap = document.createElement("div");
    wrap.id = "ga-contact-wrap";
    wrap.style.alignSelf = "flex-start";
    wrap.style.maxWidth = "70%";
    wrap.style.display = "grid";
    wrap.style.gridTemplateColumns = "1fr";
    wrap.style.gap = "10px";
    wrap.style.padding = "12px";
    wrap.style.borderRadius = "14px";
    wrap.style.border = "1px solid rgba(255,255,255,0.10)";
    wrap.style.background = "rgba(255,255,255,0.03)";

    const makeInput = (ph, type="text") => {
      const i = document.createElement("input");
      i.type = type;
      i.placeholder = ph;
      i.autocomplete = "off";
      i.style.width = "100%";
      i.style.background = "#111";
      i.style.border = "1px solid rgba(255,255,255,0.12)";
      i.style.color = "#fff";
      i.style.borderRadius = "12px";
      i.style.padding = "12px 12px";
      i.style.outline = "none";
      i.style.fontSize = "14px";
      return i;
    };

    const name = makeInput("Full Name");
    const email = makeInput("Email", "email");
    const phone = makeInput("Phone", "tel");

    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = "Submit";
    btn.style.cursor = "pointer";
    btn.style.borderRadius = "12px";
    btn.style.padding = "12px 14px";
    btn.style.border = "1px solid rgba(240,215,161,0.35)";
    btn.style.background = "rgba(176,141,87,0.18)";
    btn.style.color = "#fff";
    btn.style.fontSize = "14px";
    btn.style.fontWeight = "600";

    btn.addEventListener("click", () => {
      const n = (name.value || "").trim();
      const e = (email.value || "").trim();
      const p = (phone.value || "").trim();
      if(!n || !e || !p){
        addBubble("Please fill Name, Email, and Phone.", "bot");
        return;
      }
      $input.value = `${n} | ${e} | ${p}`;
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

    const oldOpt = document.getElementById("ga-options-wrap");
    if(oldOpt) oldOpt.remove();

    chat.push({who:"user", text});
    upsertSession(sessionId, chat);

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

      const reply = (data.reply || data.message || "No response.");
      chat.push({who:"bot", text: reply});
      upsertSession(sessionId, chat);

      addBubble(reply, "bot");

      const ui = data.ui_hints || null;
      renderOptions(ui);
      renderContactForm(ui);

    }catch(e){
      hideTyping();
      const msg = "Connection error. Please try again.";
      chat.push({who:"bot", text: msg});
      upsertSession(sessionId, chat);
      addBubble(msg, "bot");
    }
  }

  function renderHistory(){
    const all = loadAll();
    const active = getActive();
    $historyList.innerHTML = "";

    if(!all.length){
      const empty = document.createElement("div");
      empty.style.color = "rgba(255,255,255,0.6)";
      empty.style.fontSize = "13px";
      empty.style.padding = "8px 6px";
      empty.textContent = "No saved chats yet.";
      $historyList.appendChild(empty);
      return;
    }

    all.forEach(s => {
      const row = document.createElement("div");
      row.style.display = "flex";
      row.style.alignItems = "center";
      row.style.justifyContent = "space-between";
      row.style.gap = "10px";
      row.style.padding = "10px 10px";
      row.style.borderRadius = "12px";
      row.style.cursor = "pointer";
      row.style.border = (s.id === active)
        ? "1px solid rgba(240,215,161,0.45)"
        : "1px solid rgba(255,255,255,0.08)";
      row.style.background = (s.id === active)
        ? "rgba(176,141,87,0.14)"
        : "rgba(255,255,255,0.03)";

      const left = document.createElement("div");
      left.style.display = "flex";
      left.style.flexDirection = "column";
      left.style.gap = "4px";
      left.style.minWidth = "0";
      left.style.flex = "1";

      const title = document.createElement("div");
      title.style.color = "#fff";
      title.style.fontSize = "13px";
      title.style.fontWeight = "600";
      title.style.whiteSpace = "nowrap";
      title.style.overflow = "hidden";
      title.style.textOverflow = "ellipsis";
      title.textContent = s.title || "Chat";

      const time = document.createElement("div");
      time.style.color = "rgba(255,255,255,0.45)";
      time.style.fontSize = "11px";
      const d = new Date(s.updatedAt || Date.now());
      time.textContent = d.toLocaleString();

      left.appendChild(title);
      left.appendChild(time);

      const del = document.createElement("button");
      del.type = "button";
      del.title = "Delete";
      del.textContent = "🗑️";
      del.style.background = "transparent";
      del.style.border = "1px solid rgba(255,255,255,0.12)";
      del.style.color = "#fff";
      del.style.borderRadius = "10px";
      del.style.padding = "6px 8px";
      del.style.cursor = "pointer";
      del.style.fontSize = "13px";

      del.addEventListener("click", (e) => {
        e.stopPropagation();
        deleteSession(s.id);
      });

      row.addEventListener("click", () => {
        openSession(s.id);
        $historyPanel.style.display = "none";
      });

      row.appendChild(left);
      row.appendChild(del);
      $historyList.appendChild(row);
    });
  }

  function boot(){
    const active = getActive();
    const all = loadAll();
    if(active && all.some(s=>s.id===active)) openSession(active);
    else if(all[0]) openSession(all[0].id);
    else startNewSession();
    renderHistory();
  }

  $historyBtn.addEventListener("click", () => {
    $historyPanel.style.display = ($historyPanel.style.display === "none" || !$historyPanel.style.display) ? "block" : "none";
    renderHistory();
  });
  $historyClose.addEventListener("click", () => { $historyPanel.style.display = "none"; });

  document.addEventListener("click", (e) => {
    if(!$historyPanel.contains(e.target) && e.target !== $historyBtn){
      $historyPanel.style.display = "none";
    }
  });

  $send.addEventListener("click", sendMessage);
  $input.addEventListener("keydown", (e)=>{ if(e.key === "Enter") sendMessage(); });

  $new.addEventListener("click", startNewSession);
  $historyNew.addEventListener("click", () => { startNewSession(); $historyPanel.style.display = "none"; });

  boot();
})();
</script>
</div>   <!-- card -->
</div>   <!-- ga-page -->
</body>
</html>
"""

@router.get("/embed/{bot_id}", response_class=HTMLResponse)
def embed_bot(bot_id: str, response: Response):
    # ✅ allow iframe embedding (WordPress/mobile safe)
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
    BOT_META = {
      "mortgage_prequal": ("Mortgage Pre-Qualification Assistant", "Estimate your buying power in minutes"),
      "offer_builder": ("Offer Builder Assistant", "Create and submit an offer confidently"),
      "rental_application": ("Rental Application Assistant", "Apply faster with guided steps"),
      "maintenance_request": ("Maintenance Request Assistant", "Report issues and track updates"),
      "open_house_checkin": ("Open House Check-in Assistant", "Quick visitor check-in"),
      "neighborhood_guide": ("Neighborhood Guide", "Explore areas, schools, lifestyle"),
      "cma_assistant": ("CMA Assistant", "Price insights using comparable sales"),
      "transaction_status": ("Transaction Status Assistant", "Check milestones and next steps"),
      "document_checklist": ("Document Checklist Assistant", "Get the right docs, step-by-step"),
      "lead_nurture": ("Lead Nurture Assistant", "Follow-ups and next best steps"),
    }
    if bot_id not in allowed:
        return HTMLResponse("<h3>Bot not found</h3>", status_code=404)

    title, sub = BOT_META.get(bot_id, ("Assistant", "How can I help?"))

    html = (EMBED_HTML
            .replace("__BOT_ID__", bot_id)
            .replace("__BOT_TITLE__", title)
            .replace("__BOT_SUB__", sub))

    return HTMLResponse(html)