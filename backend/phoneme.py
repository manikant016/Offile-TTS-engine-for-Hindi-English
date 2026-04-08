"""Minimal language detection helpers for the offline ONNX TTS pipeline."""

from __future__ import annotations

DEVANAGARI_BLOCK_START = 0x0900
DEVANAGARI_BLOCK_END = 0x097F

LANGUAGE_ALIASES = {
    "auto": "auto",
    "en": "en",
    "eng": "en",
    "english": "en",
    "hi": "hi",
    "hin": "hi",
    "hindi": "hi",
}


def normalize_language(lang: str | None) -> str:
    if not lang:
        return "auto"
    return LANGUAGE_ALIASES.get(lang.strip().lower(), lang.strip().lower())


def is_devanagari_char(ch: str) -> bool:
    return DEVANAGARI_BLOCK_START <= ord(ch) <= DEVANAGARI_BLOCK_END


def contains_hindi(text: str) -> bool:
    return any(is_devanagari_char(ch) for ch in text)


def detect_language(text: str, preferred: str | None = None) -> str:
    normalized = normalize_language(preferred)
    if normalized != "auto":
        return normalized
    # Hindi is detected by Devanagari script; everything else falls back to English.
    if contains_hindi(text):
        return "hi"
    return "en"
