SESSIONS = {}

def get_session(bot_id: str, session_id: str):
    key = f"{bot_id}:{session_id}"
    if key not in SESSIONS:
        SESSIONS[key] = {"step": 1, "data": {}}
    return SESSIONS[key]

def reset_session(bot_id: str, session_id: str):
    key = f"{bot_id}:{session_id}"
    if key in SESSIONS:
        del SESSIONS[key]