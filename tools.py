import os
import webbrowser
import urllib.parse
import datetime
import subprocess
from pathlib import Path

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
]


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
