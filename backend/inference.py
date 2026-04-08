from __future__ import annotations

import wave
from pathlib import Path

from piper import PiperVoice

try:
    from .phoneme import detect_language
except ImportError:  # Allows running as a script from the backend folder.
    from phoneme import detect_language


class TTSModel:
    def __init__(self):
        self.project_root = Path(__file__).resolve().parent.parent
        self.output_path = self.project_root / "output.wav"
        # Each language points to a packaged ONNX voice and its config file.
        self.voice_specs = {
            "en": {
                "model": self.project_root / "en" / "en_US" / "lessac" / "low" / "en_US-lessac-low.onnx",
                "config": self.project_root / "en" / "en_US" / "lessac" / "low" / "en_US-lessac-low.onnx.json",
            },
            "hi": {
                "model": self.project_root / "hi" / "hi_IN" / "rohan" / "medium" / "hi_IN-rohan-medium.onnx",
                "config": self.project_root / "hi" / "hi_IN" / "rohan" / "medium" / "hi_IN-rohan-medium.onnx.json",
            },
        }
        self._voices: dict[str, PiperVoice] = {}
        self._warmed_languages: set[str] = set()

    def available_languages(self) -> list[str]:
        return [lang for lang, spec in self.voice_specs.items() if spec["model"].exists() and spec["config"].exists()]

    def _load_voice(self, lang: str) -> PiperVoice:
        if lang in self._voices:
            return self._voices[lang]

        spec = self.voice_specs.get(lang)
        if spec is None:
            raise ValueError(f"Unsupported language: {lang}")

        model_path = spec["model"]
        config_path = spec["config"]
        if not model_path.exists() or not config_path.exists():
            raise FileNotFoundError(
                f"Missing offline voice files for '{lang}'. Expected {model_path.name} and {config_path.name}."
            )

        # Voices are loaded lazily once and then kept in memory for fast reuse.
        voice = PiperVoice.load(model_path=model_path, config_path=config_path)
        self._voices[lang] = voice
        return voice

    def synthesize(self, text: str, lang: str = "auto") -> tuple[str, str]:
        # Auto mode routes the request to the English or Hindi ONNX voice.
        normalized = detect_language(text, lang)
        voice = self._load_voice(normalized)
        self._write_audio(voice, text)
        return str(self.output_path), normalized

    def _write_audio(self, voice: PiperVoice, text: str) -> None:
        audio = self._synthesize_audio_bytes(voice, text)
        if not audio:
            raise RuntimeError("The ONNX voice returned no audio samples.")

        with wave.open(str(self.output_path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(voice.config.sample_rate)
            wav_file.writeframes(audio)

    def _synthesize_audio_bytes(self, voice: PiperVoice, text: str) -> bytes:
        return b"".join(chunk.audio_int16_bytes for chunk in voice.synthesize(text))

    def preload(self, languages: list[str] | None = None) -> None:
        # Preloading removes the model-load penalty from the first user request.
        for lang in languages or self.available_languages():
            self._load_voice(lang)

    def warmup(self, sample_texts: dict[str, str] | None = None) -> None:
        default_texts = {
            "en": "Hello.",
            "hi": "\u0928\u092e\u0938\u094d\u0924\u0947.",
        }
        texts = sample_texts or default_texts

        for lang in self.available_languages():
            if lang in self._warmed_languages:
                continue

            voice = self._load_voice(lang)
            warmup_text = texts.get(lang, "Hello.")
            # A tiny synthesis run forces ONNX/eSpeak internals to initialize upfront.
            audio = self._synthesize_audio_bytes(voice, warmup_text)
            if not audio:
                raise RuntimeError(f"Warmup returned no audio for language '{lang}'.")
            self._warmed_languages.add(lang)
