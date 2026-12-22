import os
import webbrowser
import urllib.parse
import datetime
import subprocess
from pathlib import Path

import memory
from windows_tools import WINDOWS_TOOLS, WINDOWS_TOOL_HANDLERS

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "open_vscode",
            "description": "Open Visual Studio Code in the current folder.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_url",
            "description": "Open a URL in the default web browser.",
            "parameters": {
                "type": "object",
                "properties": {"url": {"type": "string", "description": "The full URL to open."}},
                "required": ["url"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_youtube",
            "description": "Search something on YouTube and open the results in the browser.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "What to search on YouTube."}},
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "take_screenshot",
            "description": "Take a screenshot of the screen and save it as a PNG file.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Get the current local time.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_memory",
            "description": "Save a lasting personal fact/preference/path (key-value).",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {"type": "string", "description": "Short fact key (e.g. 'gf_name', 'office_path')."},
                    "value": {"type": "string", "description": "The fact value to remember."},
                },
                "required": ["key", "value"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_memory",
            "description": "Search saved facts by keyword (matches key or value).",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "Keyword to search in saved facts."}},
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_memory",
            "description": "Delete a saved fact by key.",
            "parameters": {
                "type": "object",
                "properties": {"key": {"type": "string", "description": "Fact key to delete."}},
                "required": ["key"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_note",
            "description": "Add a new task/reminder note.",
            "parameters": {
                "type": "object",
                "properties": {"content": {"type": "string", "description": "The note content."}},
                "required": ["content"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_notes",
            "description": "List pending (undone) notes, or all notes if include_done is true.",
            "parameters": {
                "type": "object",
                "properties": {"include_done": {"type": "boolean", "description": "Include completed notes too."}},
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "complete_note",
            "description": "Mark a note as completed by its id.",
            "parameters": {
                "type": "object",
                "properties": {"note_id": {"type": "integer", "description": "Note id to mark complete."}},
                "required": ["note_id"],
                "additionalProperties": False,
            },
        },
    },
]

TOOLS += WINDOWS_TOOLS


def open_vscode():
    try:
        subprocess.Popen("code .", shell=True)
    except Exception as exc:
        return f"VS Code nahi khul paaya: {exc}"
    return "VS Code khol diya."


def open_url(url):
    webbrowser.open(url)
    return f"URL khol diya: {url}"


def search_youtube(query):
    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
    webbrowser.open(url)
    return f"YouTube par search kiya gaya: {query}"


def take_screenshot():
    try:
        from PIL import ImageGrab
    except ImportError:
        return "Screenshot lene ke liye Pillow install nahi hai."
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = Path(f"screenshot_{stamp}.png")
    ImageGrab.grab().save(path)
    return f"Screenshot save kar diya: {path}"


def get_current_time():
    return datetime.datetime.now().strftime("%I:%M %p")


def save_memory(key, value):
    memory.save_fact(key, value)
    return f"Yaad rakh liya: {key} = {value}"


def search_memory(query):
    results = memory.search_facts(query)
    if not results:
        return f"Mujhe '{query}' se milne wala koi fact nahi mila."
    lines = [f"{r['key']}: {r['value']}" for r in results]
    return "Mile facts:\n" + "\n".join(lines)


def delete_memory(key):
    if memory.delete_fact(key):
        return f"Fact delete kar diya: {key}"
    return f"Koi fact nahi mila is key ke liye: {key}"


def add_note(content):
    note_id = memory.add_note(content)
    return f"Note add kar diya (id: {note_id}): {content}"


def list_notes(include_done=False):
    notes = memory.list_notes(include_done=include_done)
    if not notes:
        return "Koi note nahi hai."
    label = "sabhi notes" if include_done else "pending notes"
    lines = [f"[{n['id']}] {n['content']}" + (" (done)" if n["done"] else "") for n in notes]
    return f"{label}:\n" + "\n".join(lines)


def complete_note(note_id):
    if memory.complete_note(note_id):
        return f"Note complete mark kar diya: {note_id}"
    return f"Note nahi mila ya pehle se complete hai: {note_id}"


TOOL_MAP = {
    "open_vscode": open_vscode,
    "open_url": open_url,
    "search_youtube": search_youtube,
    "take_screenshot": take_screenshot,
    "get_current_time": get_current_time,
    "save_memory": save_memory,
    "search_memory": search_memory,
    "delete_memory": delete_memory,
    "add_note": add_note,
    "list_notes": list_notes,
    "complete_note": complete_note,
}
TOOL_MAP.update(WINDOWS_TOOL_HANDLERS)
