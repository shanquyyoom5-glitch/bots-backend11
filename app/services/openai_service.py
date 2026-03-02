import os
from openai import OpenAI
from app.core.config import OPENAI_API_KEY

SYSTEM_PROMPT_RE = """
You are an assistant for a real-estate agency.
Give general guidance, keep it short, and ask 1-2 follow-up questions if needed.
Never provide legal or financial advice. Always add a short disclaimer when discussing money.
"""

client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

def ask_openai(user_prompt: str) -> str:
    if not client:
        return "AI is not configured (missing OPENAI_API_KEY)."

    try:
        resp = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT_RE},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=int(os.getenv("OPENAI_MAX_TOKENS", "500")),
            timeout=float(os.getenv("OPENAI_TIMEOUT", "20")),
        )
        return resp.choices[0].message.content

    except Exception as e:
        # crash-proof fallback
        print(f"[openai] error: {e}")
        return (
            "Sorry — the assistant is temporarily busy. "
            "Please try again in a moment, or share your details and our team can help."
        )