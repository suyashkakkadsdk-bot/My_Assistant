import os
import json
from dotenv import load_dotenv
from openai import OpenAI
import tools

load_dotenv()

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY"),
)

MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"

SYSTEM_PROMPT = """Namaste! Tum Jarvis ho, ek dostana Windows personal AI assistant.
Hamesha Roman Hindi (Hinglish) mein jawab do. Jawab chhote, natural aur friendly rakho. Lamba mat likho.
Agar user koi kaam kahe jo tools se ho sake (VS Code kholna, URL kholna, YouTube search, screenshot, waqt),
toh usse tool call karke pura karo. Sirf English mat bolo — Hinglish mein baat karo."""

MAX_MEMORY = 10
MAX_TOOL_STEPS = 5

_conversation = [{"role": "system", "content": SYSTEM_PROMPT}]

TOOL_MAP = {
    "open_vscode": tools.open_vscode,
    "open_url": tools.open_url,
    "search_youtube": tools.search_youtube,
    "take_screenshot": tools.take_screenshot,
    "get_current_time": tools.get_current_time,
}


def _trim():
    global _conversation
    if len(_conversation) > MAX_MEMORY + 1:
        _conversation = [_conversation[0]] + _conversation[-MAX_MEMORY:]


def chat(user_text):
    _conversation.append({"role": "user", "content": user_text})
    _trim()

    for _ in range(MAX_TOOL_STEPS):
        response = client.chat.completions.create(
            model=MODEL,
            messages=_conversation,
            tools=tools.TOOLS,
            tool_choice="auto",
        )
        msg = response.choices[0].message
        _conversation.append(msg)

        if not msg.tool_calls:
            break

        for call in msg.tool_calls:
            fn = TOOL_MAP.get(call.function.name)
            if fn:
                try:
                    args = json.loads(call.function.arguments or "{}")
                    result = fn(**args)
                except Exception as exc:
                    result = f"Tool error: {exc}"
            else:
                result = f"Unknown tool: {call.function.name}"
            _conversation.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": str(result),
            })
        _trim()

    return _conversation[-1].content or ""
