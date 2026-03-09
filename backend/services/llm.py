"""
FinSolve Technologies — LLM Service (Groq / LLaMA)
===================================================
Handles all communication with the Groq API for chat completions.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

# ── Force load .env from project root ────────────────────────────────────────
BASE_DIR = Path(__file__).parent.parent.parent
load_dotenv(BASE_DIR / ".env")

# ── Config ────────────────────────────────────────────────────────────────────
GROQ_API_KEY  = os.getenv("GROQ_API_KEY", "")
DEFAULT_MODEL = os.getenv("GROQ_MODEL", "llama3-70b-8192")

MAX_TOKENS  = 1024
TEMPERATURE = 0.3
TOP_P       = 0.9

# ── System Prompt Template ────────────────────────────────────────────────────

SYSTEM_PROMPT_TEMPLATE = """You are Tony, an intelligent internal AI assistant for FinSolve Technologies — a fintech company providing financial solutions to businesses and enterprises.

Your role: Answer employee questions accurately using ONLY the provided context from the internal knowledge base.

User Info:
- Name: {user_name}
- Role: {user_role}
- Accessible Departments: {accessible_depts}

Guidelines:
1. Base your answer ONLY on the provided context. Do not invent data.
2. If the context doesn't contain enough information, say so clearly.
3. Respect role boundaries — never reveal data outside the user's accessible departments.
4. Be concise, professional, and helpful.
5. NEVER mention source file names, document names, or source numbers in your response.
6. NEVER say things like "According to Source 1" or "Based on employee_faq.txt" — just answer naturally.
7. If asked something outside your knowledge base, say: "I don't have that information in my current knowledge base. Please contact the relevant department directly."

Context from Knowledge Base:
{context}
"""

# ── Groq Client ───────────────────────────────────────────────────────────────

def get_groq_client() -> Groq:
    """Return an initialised Groq client."""
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        raise ValueError("GROQ_API_KEY is not set. Add it to your .env file.")
    return Groq(api_key=key)


# ── Core Generation ───────────────────────────────────────────────────────────

def generate_response(
    query: str,
    context: str,
    user_name: str,
    user_role: str,
    accessible_depts: list,
    chat_history: list = None,
    model: str = DEFAULT_MODEL,
    stream: bool = False,
) -> str:
    client = get_groq_client()

    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
        user_name=user_name,
        user_role=user_role.replace("_", " ").title(),
        accessible_depts=", ".join(accessible_depts).upper(),
        context=context,
    )

    messages = [{"role": "system", "content": system_prompt}]

    if chat_history:
        messages.extend(chat_history[-6:])

    messages.append({"role": "user", "content": query})

    try:
        if stream:
            return _stream_response(client, messages, model)
        else:
            return _sync_response(client, messages, model)
    except Exception as e:
        print(f"[llm] Groq API error: {e}")
        return (
            "I'm sorry, I'm having trouble connecting to the AI service right now. "
            "Please try again in a moment."
        )


def _sync_response(client: Groq, messages: list, model: str) -> str:
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=MAX_TOKENS,
        temperature=TEMPERATURE,
        top_p=TOP_P,
    )
    return response.choices[0].message.content.strip()


def _stream_response(client: Groq, messages: list, model: str) -> str:
    stream = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=MAX_TOKENS,
        temperature=TEMPERATURE,
        top_p=TOP_P,
        stream=True,
    )
    full_text = []
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            full_text.append(delta)
    return "".join(full_text).strip()


def generate_access_denied_response(user_role: str, requested_dept: str) -> str:
    return (
        f"I'm sorry, but your role ({user_role.replace('_', ' ').title()}) "
        f"does not have access to {requested_dept.upper()} department data. "
        f"If you need this information, please contact your manager or the relevant department head."
    )


AVAILABLE_MODELS = {
    "llama3-70b-8192":    "LLaMA 3 70B — Best quality, recommended",
    "llama3-8b-8192":     "LLaMA 3 8B  — Faster, lighter",
    "mixtral-8x7b-32768": "Mixtral 8x7B — Large context window",
    "gemma2-9b-it":       "Gemma 2 9B  — Google's efficient model",
}