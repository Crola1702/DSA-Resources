"""Minimal voice-over helpers imported by common.py.

The slides have no voice-over, so only these three functions are needed: without clips in narration/,
Explainer.say() just shows text and the slide deck turns each say() into a speaker note.
"""
import hashlib
import json
import os
import wave
from pathlib import Path

DIR = Path(__file__).parent / "narration"
VOICE_OVERRIDE = os.environ.get("VO_VOICE")


def translate(text, script, lang):
    """English caption -> caption in `lang` from translations/<video>.<lang>.json (falls back to the input)."""
    f = Path(__file__).parent / "translations" / f"{Path(script).stem}.{lang}.json"
    return json.loads(f.read_text()).get(text, text) if lang != "en" and f.exists() else text


def wav_path(text):
    key = f"{VOICE_OVERRIDE}|{text}" if VOICE_OVERRIDE else text
    return DIR / f"{hashlib.sha1(key.encode()).hexdigest()[:10]}.wav"


def wav_seconds(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()
