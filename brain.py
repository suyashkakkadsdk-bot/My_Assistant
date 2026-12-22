import os
import json
from dotenv import load_dotenv
from openai import OpenAI
import tools
import memory
from tools import TOOL_MAP

load_dotenv()

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY"),
)

MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"

MAX_MEMORY = 10
MAX_TOOL_STEPS = 5


SYSTEM_PROMPT_BASE = """Namaste! Tum Jarvis ho, ek dostana Windows personal AI assistant.
Hamesha Roman Hindi (Hinglish) mein jawab do. Jawab chhote, natural aur friendly rakho. Lamba mat likho.
Agar user koi kaam kahe jo tools se ho sake (VS Code kholna, URL kholna, YouTube search, screenshot, waqt, yaad rakhna, yaad karna, notes), toh usse tool call karke pura karo. Sirf English mat bolo — Hinglish mein baat karo.
Jawab hamesha plain conversational text mein do — koi Markdown formatting (`**`, `*`, `#`, ya backticks) na lagayen, taki TTS clean padh sake.

Jarvis system bhi control kar sakta hai:
- Battery/CPU/RAM/disk status: get_system_status (battery charge kitna hai, CPU/RAM usage, disk storage, laptop/system status)
- Volume: control_volume (get/set/up/down/mute/unmute/toggle_mute)
- Brightness: control_brightness (get/set/up/down)
- Apps/folders: open_app (allowed apps only)
- Clipboard: get_clipboard / set_clipboard
- Files: search_files (downloads/documents/desktop/pictures/music/project/home)
- Screen: lock_screen

Agar user koi lasting personal fact, preference ya path bataye (jaise naam, ghar ka pata, pasandida cheez), toh save_memory tool use karke use yaad rakho. Tasks/reminders ke liye add_note, list_notes aur complete_note use karo. Neeche diye gaye saved facts ko directly padho aur relevant hone par unke hisaab se jawab do:

Hamesha tool result ko saccha maano — agar koi tool error return kare, toh kabhi mat kehna ki action successful hua. System info ke liye hamesha get_system_status tool call karo, screenshot ke bajaye.

{saved_facts_block}"""


def _build_system_prompt():
    facts_block = memory.format_facts_for_prompt()
    if facts_block:
        return SYSTEM_PROMPT_BASE.replace("{saved_facts_block}", "\nSaved facts:\n" + facts_block)
    return SYSTEM_PROMPT_BASE.replace("{saved_facts_block}", "")


_conversation = []  # session working memory; plain text only after each turn


def _trim(conv):
    if len(conv) > MAX_MEMORY + 1:
        return [conv[0]] + conv[-MAX_MEMORY:]
    return conv


def chat(user_text):
    global _conversation

    # Fresh system prompt with latest facts injected on every call
    system_msg = {"role": "system", "content": _build_system_prompt()}

    if not _conversation:
        # First call ever: load recent plain-text history from persistent memory
        _conversation = [system_msg]
        for msg in memory.get_recent_messages(MAX_MEMORY):
            _conversation.append({"role": msg["role"], "content": msg["content"]})
    else:
        # Subsequent call: swap in refreshed system prompt, keep existing plain-text history
        _conversation[0] = system_msg

    # Persist ONLY the final plain-text user prompt
    memory.save_message("user", user_text)

    # Working copy for the API loop — tool-call/tool-response messages live HERE only,
    # never persisted to memory or carried into _conversation across turns.
    working = list(_conversation)
    working.append({"role": "user", "content": user_text})
    working = _trim(working)

    final_reply = ""
    for _ in range(MAX_TOOL_STEPS):
        response = client.chat.completions.create(
            model=MODEL,
            messages=working,
            tools=tools.TOOLS,
            tool_choice="auto",
        )
        msg = response.choices[0].message
        working.append(msg)

        if not msg.tool_calls:
            final_reply = msg.content or ""
            break

        for call in msg.tool_calls:
            fn = TOOL_MAP.get(call.function.name)
            args_preview = (call.function.arguments or "{}")
            if len(args_preview) > 80:
                args_preview = args_preview[:77] + "..."
            if fn:
                print(f"[tool] {call.function.name}({args_preview})")
                try:
                    args = json.loads(call.function.arguments or "{}")
                    result = fn(**args)
                    print(f"[tool] {call.function.name} -> {str(result)[:120]}")
                except Exception as exc:
                    result = f"Tool error: {exc}"
                    print(f"[tool] {call.function.name} ERROR: {exc}")
            else:
                result = f"Unknown tool: {call.function.name}"
                print(f"[tool] {call.function.name} -> UNKNOWN TOOL (not in dispatcher)")
            working.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": str(result),
            })
        working = _trim(working)

    # If the loop exhausted all steps on tool calls, get one final plain-text reply
    if not final_reply:
        response = client.chat.completions.create(
            model=MODEL,
            messages=working,
            tools=tools.TOOLS,
            tool_choice="none",
        )
        final_reply = response.choices[0].message.content or ""

    # Persist ONLY the final plain-text assistant reply
    memory.save_message("assistant", final_reply)

    # Fold the plain-text turn into session working memory (no tool schemas)
    _conversation.append({"role": "user", "content": user_text})
    _conversation.append({"role": "assistant", "content": final_reply})
    _conversation = _trim(_conversation)

    return final_reply
