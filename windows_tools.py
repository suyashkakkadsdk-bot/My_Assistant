import os
import shutil
import subprocess
import time
import ctypes
from ctypes import POINTER
from pathlib import Path

import psutil
import pyperclip

try:
    import comtypes
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from comtypes import CLSCTX_ALL
except Exception:
    comtypes = None
    AudioUtilities = None
    IAudioEndpointVolume = None
    CLSCTX_ALL = None
    POINTER = None

try:
    import screen_brightness_control as sbc
except Exception:
    sbc = None


SYSTEM_DRIVE = Path(os.environ.get("SystemDrive", "C:"))


def _volume_interface():
    if comtypes is None or AudioUtilities is None or IAudioEndpointVolume is None or CLSCTX_ALL is None or POINTER is None:
        return None, False, "pycaw/comtypes uplabdh nahi hai."
    initialized = False
    try:
        comtypes.CoInitialize()
        initialized = True
    except OSError:
        # Already initialized in another COM apartment/mode
        pass
    except Exception:
        pass
    try:
        device = AudioUtilities.GetSpeakers()
        if device is None:
            return None, initialized, "Audio device mila nahi: koi default playback device mila nahi."
        volume = None
        # Prefer EndpointVolume if present (already an IAudioEndpointVolume pointer)
        if hasattr(device, "EndpointVolume") and device.EndpointVolume is not None:
            volume = device.EndpointVolume
        # Fall back to Activate + cast only if EndpointVolume is absent
        elif hasattr(device, "Activate"):
            interface = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = ctypes.cast(interface, POINTER(IAudioEndpointVolume))
        if volume is None:
            return None, initialized, "Audio device mila nahi: volume interface mila nahi."
        return volume, initialized, None
    except Exception as exc:
        msg = str(exc)
        # Reserve "Audio device mila nahi" for missing/unplugged devices;
        # report unexpected Python bugs (e.g. AttributeError) as Volume control error.
        if "no audio device" in msg.lower() or "device not found" in msg.lower() or "device mila nahi" in msg:
            return None, initialized, f"Audio device mila nahi: {msg}"
        return None, initialized, f"Volume control error: {exc}"


def _release_volume(volume, initialized):
    if volume is not None:
        try:
            volume.Release()
        except Exception:
            pass
    if initialized:
        try:
            comtypes.CoUninitialize()
        except Exception:
            pass


# ── Tool schemas ──────────────────────────────────────────────────────────

WINDOWS_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_system_status",
            "description": "Check system status: battery charge percentage, charging/discharging state, CPU percent, RAM used/total GB and percent, and free disk space on C: drive. Use for queries like battery, battry, charge kitna hai, CPU, RAM, memory usage, disk, storage, laptop/system status.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "control_volume",
            "description": "Get, set, increase, decrease, mute, unmute, or toggle system volume on the default Windows playback device (speaker/headphones). Use for volume up/down, mute, unmute, volume kitna hai.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "description": "get, set, up, down, mute, unmute, or toggle_mute"},
                    "level": {"type": "integer", "description": "Volume level 0-100 (for 'set' action)."},
                },
                "required": ["action"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "control_brightness",
            "description": "Get, set, increase, or decrease screen brightness (0-100). Use for brightness kitna hai, screen brightness badhaya/ghatao.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "description": "get, set, up, or down"},
                    "level": {"type": "integer", "description": "Brightness level 0-100 (for 'set' action)."},
                },
                "required": ["action"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_app",
            "description": "Open an allowed app or safe user folder by name.",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string", "description": "App or folder name from the allowlist."}},
                "required": ["name"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_clipboard",
            "description": "Read text from the clipboard (capped at 2000 chars).",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_clipboard",
            "description": "Copy text to the clipboard.",
            "parameters": {
                "type": "object",
                "properties": {"text": {"type": "string", "description": "Text to copy to clipboard."}},
                "required": ["text"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search files by name in a safe user folder.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Filename substring to search."},
                    "folder": {"type": "string", "description": "Safe folder key: downloads, documents, desktop, pictures, music, project, home."},
                    "limit": {"type": "integer", "description": "Max results (1-20)."},
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lock_screen",
            "description": "Lock the Windows workstation.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
]


# ── Tool handlers ─────────────────────────────────────────────────────────

def get_system_status():
    try:
        battery = psutil.sensors_battery()
        if battery is not None:
            batt_text = f"{battery.percent}% {'charging' if battery.power_plugged else 'discharging'}"
        else:
            batt_text = "Battery nahi mila (desktop ho sakta hai)."
    except Exception:
        batt_text = "Battery jaankari uplabdh nahi."

    cpu = psutil.cpu_percent(interval=0.5)
    mem = psutil.virtual_memory()
    mem_used_gb = mem.used / (1024 ** 3)
    mem_total_gb = mem.total / (1024 ** 3)
    disk = psutil.disk_usage(str(SYSTEM_DRIVE))
    disk_free_gb = disk.free / (1024 ** 3)

    return (
        f"Battery: {batt_text}. "
        f"CPU: {cpu}%. "
        f"RAM: {mem_used_gb:.1f}/{mem_total_gb:.1f} GB ({mem.percent}%). "
        f"C: drive free: {disk_free_gb:.1f} GB."
    )


def control_volume(action, level=None):
    volume, initialized, err = _volume_interface()
    if err:
        return err

    try:
        if action == "get":
            scalar = volume.GetMasterVolumeLevelScalar()
            mute = volume.GetMute()
            pct = int(scalar * 100)
            state = "muted" if mute else "unmuted"
            return f"Volume {pct}% hai, {state}."

        if action == "set":
            if level is None:
                return "Level bataiye (0-100)."
            level = max(0, min(100, int(level)))
            volume.SetMasterVolumeLevelScalar(level / 100.0, None)
            return f"Volume set kar diya {level}%."

        if action == "up":
            volume.VolumeStepUp()
            scalar = volume.GetMasterVolumeLevelScalar()
            return f"Volume badha diya: {int(scalar * 100)}%."

        if action == "down":
            volume.VolumeStepDown()
            scalar = volume.GetMasterVolumeLevelScalar()
            return f"Volume ghata diya: {int(scalar * 100)}%."

        if action == "mute":
            volume.SetMute(1, None)
            return "Volume mute kar diya."

        if action == "unmute":
            volume.SetMute(0, None)
            return "Volume unmute kar diya."

        if action == "toggle_mute":
            mute = volume.GetMute()
            volume.SetMute(0 if mute else 1, None)
            return f"Volume {'unmute' if mute else 'mute'} kar diya."

        return f"Unknown volume action: {action}"
    finally:
        _release_volume(volume, initialized)


def control_brightness(action, level=None):
    if sbc is None:
        return "Brightness control uplabdh nahi hai."

    try:
        current = sbc.get_brightness(display=0)
        cur = current[0] if isinstance(current, list) else current
    except Exception as exc:
        return f"Brightness nahi mila (external display ya unsupported): {exc}"

    try:
        if action == "get":
            return f"Brightness {cur}% hai."

        if action == "set":
            if level is None:
                return "Level bataiye (0-100)."
            level = max(0, min(100, int(level)))
            sbc.set_brightness(level, display=0)
            return f"Brightness set kar diya {level}%."

        if action == "up":
            new = min(100, cur + 10)
            sbc.set_brightness(new, display=0)
            return f"Brightness badha diya: {new}%."

        if action == "down":
            new = max(0, cur - 10)
            sbc.set_brightness(new, display=0)
            return f"Brightness ghata diya: {new}%."

        return f"Unknown brightness action: {action}"
    except Exception as exc:
        return f"Brightness control nahi kar sakta: {exc}"


APP_ALLOWLIST = {
    "chrome": ["chrome.exe"],
    "edge": ["msedge.exe"],
    "notepad": ["notepad.exe"],
    "calculator": ["calc.exe"],
    "explorer": ["explorer.exe"],
    "cmd": ["cmd.exe"],
    "powershell": ["powershell.exe"],
    "terminal": ["wt.exe"],
    "task_manager": ["taskmgr.exe"],
    "settings": ["ms-settings:"],
    "spotify": ["spotify.exe"],
    "paint": ["mspaint.exe"],
    "vscode": ["code.exe"],
}

APP_PATHS = {
    "chrome": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ],
    "spotify": [
        r"C:\Users\%USERNAME%\AppData\Roaming\Spotify\Spotify.exe",
        r"C:\Program Files\Spotify\Spotify.exe",
        r"C:\Program Files (x86)\Spotify\Spotify.exe",
    ],
    "vscode": [
        r"C:\Users\%USERNAME%\AppData\Local\Programs\Microsoft VS Code\Code.exe",
        r"C:\Program Files\Microsoft VS Code\Code.exe",
    ],
}

SAFE_FOLDERS = {
    "desktop": os.path.join(os.path.expanduser("~"), "Desktop"),
    "downloads": os.path.join(os.path.expanduser("~"), "Downloads"),
    "documents": os.path.join(os.path.expanduser("~"), "Documents"),
    "pictures": os.path.join(os.path.expanduser("~"), "Pictures"),
    "music": os.path.join(os.path.expanduser("~"), "Music"),
    "project": os.path.abspath(os.path.dirname(__file__)),
    "home": os.path.expanduser("~"),
}


def open_app(name):
    key = name.strip().lower()
    if key not in APP_ALLOWLIST:
        return f"App '{name}' allowlist mein nahi hai."

    exe_names = APP_ALLOWLIST[key]

    # Try shutil.which first
    for exe in exe_names:
        found = shutil.which(exe)
        if found:
            try:
                subprocess.Popen([found])
                return f"{name} khol diya."
            except Exception as exc:
                return f"{name} nahi khul paaya: {exc}"

    # Try known install paths for Chrome/Spotify/VS Code
    if key in APP_PATHS:
        for path_tpl in APP_PATHS[key]:
            path = os.path.expandvars(path_tpl)
            if os.path.exists(path):
                try:
                    subprocess.Popen([path])
                    return f"{name} khol diya."
                except Exception as exc:
                    return f"{name} nahi khul paaya: {exc}"

    # ms-settings: special case
    if key == "settings":
        try:
            os.startfile("ms-settings:")
            return "Settings khol diya."
        except Exception as exc:
            return f"Settings nahi khul paaya: {exc}"

    return f"App '{name}' install nahi mila."


def get_clipboard():
    try:
        text = pyperclip.paste()
    except Exception as exc:
        return f"Clipboard nahi padha gaya: {exc}"
    if not text:
        return "Clipboard khali hai."
    truncated = len(text) > 2000
    result = text[:2000]
    if truncated:
        result += "\n... (clipboard text capped at 2000 chars)"
    return result


def set_clipboard(text):
    try:
        pyperclip.copy(text)
    except Exception as exc:
        return f"Clipboard mein copy nahi ho paaya: {exc}"
    return f"Clipboard mein copy kar diya: {len(text)} character."


def _human_size(size_bytes):
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    if size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024 ** 2):.1f} MB"
    return f"{size_bytes / (1024 ** 3):.1f} GB"


def search_files(query, folder="downloads", limit=10):
    key = folder.strip().lower()
    if key not in SAFE_FOLDERS:
        return f"Folder '{folder}' allowlist mein nahi hai."

    root = SAFE_FOLDERS[key]
    if not os.path.isdir(root):
        return f"Folder '{folder}' mila nahi: {root}"

    try:
        limit = max(1, min(20, int(limit)))
    except Exception:
        limit = 10

    q = query.strip().lower()
    if not q:
        return "Search query bataiye."

    skip_dirs = {"venv", ".venv", "node_modules", ".git", "__pycache__", "AppData"}
    matches = []
    start = time.time()
    time_cap = 5.0

    for dirpath, dirnames, filenames in os.walk(root):
        if time.time() - start > time_cap:
            break
        dirnames[:] = [d for d in dirnames if d.lower() not in skip_dirs]
        for fname in filenames:
            if q in fname.lower():
                full = os.path.join(dirpath, fname)
                try:
                    size = os.path.getsize(full)
                except Exception:
                    size = 0
                matches.append({"name": fname, "path": full, "size": _human_size(size)})
                if len(matches) >= limit:
                    break

    if not matches:
        return f"'{query}' se milne wali koi file nahi mili {folder} mein."
    lines = [f"{m['name']} — {m['size']}\n  {m['path']}" for m in matches]
    return f"{len(matches)} file(ain) mili:\n" + "\n".join(lines)


def lock_screen():
    try:
        ctypes.windll.user32.LockWorkStation()
        return "Screen lock kar diya."
    except Exception as exc:
        return f"Screen lock nahi ho paaya: {exc}"


WINDOWS_TOOL_HANDLERS = {
    "get_system_status": get_system_status,
    "control_volume": control_volume,
    "control_brightness": control_brightness,
    "open_app": open_app,
    "get_clipboard": get_clipboard,
    "set_clipboard": set_clipboard,
    "search_files": search_files,
    "lock_screen": lock_screen,
}
