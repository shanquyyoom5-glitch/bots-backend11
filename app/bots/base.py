def parse_pipe_fields(msg: str, expected: int):
    parts = [p.strip() for p in msg.split("|")]
    if len(parts) < expected:
        return None
    return parts

def ui_options(options):
    return {"type": "options", "options": options}

def ui_text():
    return {"type": "text"}

def ui_contact_form():
    return {"type": "contact_form"}

def ui_done():
    return {"type": "done"}

def ui_confirmation():
    return {"type": "confirmation"}

def ui_file_upload(endpoint="/upload", accept=None, multiple=True):
    return {
        "type": "file_upload",
        "endpoint": endpoint,
        "accept": accept or [".pdf", ".jpg", ".jpeg", ".png"],
        "multiple": multiple
    }