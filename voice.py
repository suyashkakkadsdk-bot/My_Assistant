import asyncio
import os
import struct
import tempfile
import time

import edge_tts
import pygame
import pyaudio
import speech_recognition as sr

VOICE = "hi-IN-MadhurNeural"
MIC_INDEX_ENV = os.getenv("MIC_INDEX")
STT_LANGUAGE = os.getenv("STT_LANGUAGE", "hi-IN")


def _select_mic():
    p = pyaudio.PyAudio()
    selected_index = None
    selected_name = "system default"
    selected_host_api = ""

    input_devices = []
    for i in range(p.get_device_count()):
        try:
            info = p.get_device_info_by_index(i)
        except OSError:
            continue
        if info.get("maxInputChannels", 0) > 0:
            try:
                host_api = p.get_host_api_info_by_index(info["hostApi"]).get("name", "")
            except OSError:
                host_api = ""
            input_devices.append({
                "index": i,
                "name": info.get("name", ""),
                "host_api": host_api,
                "host_api_index": info["hostApi"],
            })

    if MIC_INDEX_ENV is not None:
        try:
            idx = int(MIC_INDEX_ENV)
            dev = next((d for d in input_devices if d["index"] == idx), None)
            if dev:
                selected_index = idx
                selected_name = dev["name"]
                selected_host_api = dev["host_api"]
        except ValueError:
            pass

    if selected_index is None:
        for d in input_devices:
            if "mme" in d["host_api"].lower() and "oneplus" in d["name"].lower():
                selected_index = d["index"]
                selected_name = d["name"]
                selected_host_api = d["host_api"]
                break

    if selected_index is None:
        for d in input_devices:
            if "oneplus" in d["name"].lower():
                selected_index = d["index"]
                selected_name = d["name"]
                selected_host_api = d["host_api"]
                break

    if selected_index is None:
        try:
            default = p.get_default_input_device_info()
            selected_name = default.get("name", "system default")
            selected_host_api = p.get_host_api_info_by_index(default["hostApi"]).get("name", "")
        except OSError:
            selected_name = "system default"
            selected_host_api = ""

    print(
        f"Mic selected: index={selected_index}, host_api={selected_host_api!r}, name={selected_name!r}"
    )
    p.terminate()
    return selected_index


_MIC_INDEX = _select_mic()


def speak(text):
    async def _synthesize():
        communicate = edge_tts.Communicate(text, VOICE)
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            path = tmp.name
        await communicate.save(path)
        return path

    path = asyncio.run(_synthesize())
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()
        clock = pygame.time.Clock()
        while pygame.mixer.music.get_busy():
            clock.tick(10)
        pygame.mixer.music.stop()
        pygame.mixer.music.unload()
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    time.sleep(0.4)


def _peak_amplitude(audio):
    raw = audio.get_raw_data()
    sample_width = audio.sample_width
    if sample_width == 2 and len(raw) >= 2:
        count = len(raw) // 2
        fmt = "<" + "h" * count
        samples = struct.unpack(fmt, raw)
        return max(abs(s) for s in samples) if samples else 0
    return 0


def listen():
    recognizer = sr.Recognizer()
    recognizer.pause_threshold = 1.0
    recognizer.dynamic_energy_threshold = True

    try:
        with sr.Microphone(device_index=_MIC_INDEX) as source:
            print("Boliye... (sun raha hoon)")
            recognizer.adjust_for_ambient_noise(source, duration=0.8)
            audio = recognizer.listen(source, timeout=6, phrase_time_limit=10)
    except sr.WaitTimeoutError:
        print("Jarvis: Koi awaaz nahi aayi. Phir se koshish kijiye.")
        return None
    except OSError as exc:
        print(f"Jarvis: Mic kholne mein dikkat aayi (earbuds disconnect toh nahi?): {exc}")
        return None

    duration = len(audio.get_raw_data()) / float(audio.sample_rate * audio.sample_width)
    peak = _peak_amplitude(audio)

    try:
        text = recognizer.recognize_google(audio, language=STT_LANGUAGE)
        print(f"You (voice): {text}")
        print(f"Audio: {duration:.2f}s, peak amplitude: {peak}")
        return text
    except sr.UnknownValueError:
        print("Jarvis: Samajh nahi aaya. Phir se boliye.")
        print(f"Audio: {duration:.2f}s, peak amplitude: {peak}")
        return None
    except sr.RequestError as exc:
        print(f"Jarvis: Speech service error: {exc}")
        print(f"Audio: {duration:.2f}s, peak amplitude: {peak}")
        return None
