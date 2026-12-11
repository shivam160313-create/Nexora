"""Browser Speech API voice provider utilizing native Web Speech recognition and synthesis."""

from __future__ import annotations

from typing import Any, Dict

from .base import VoiceProvider


class BrowserVoiceProvider(VoiceProvider):
    """Voice provider that instructs the frontend to leverage native browser Web Speech APIs.

    Zero-credential, privacy-friendly voice interface supported out-of-the-box in modern browsers.
    """

    provider_name: str = "browser"
    requires_credentials: bool = False

    async def get_config(self) -> dict[str, Any]:
        """Return frontend configuration instructing browser-side speech recognition and synthesis."""
        return {
            "provider": self.provider_name,
            "requires_credentials": self.requires_credentials,
            "speech_recognition_api": "webkitSpeechRecognition" or "SpeechRecognition",
            "speech_synthesis_api": "speechSynthesis",
            "supported_languages": [
                {"code": "en-US", "name": "English (US)", "default": True},
                {"code": "hi-IN", "name": "Hindi (India)", "default": False},
                {"code": "en-IN", "name": "Hinglish / Indian English", "default": False},
            ],
            "default_language": "en-US",
            "sample_rate": 16000,
            "browser_compatibility": {
                "google_chrome": "Fully supported (continuous & push-to-talk)",
                "microsoft_edge": "Fully supported (high-quality neural synthesis)",
                "mozilla_firefox": "Limited (synthesis supported; recognition requires dom.webservices.enabled)",
                "apple_safari": "Supported (user gesture required to initiate speech recognition)",
            },
            "instructions": (
                "Use the browser's window.SpeechRecognition and window.speechSynthesis. "
                "No backend audio streaming required."
            ),
        }

    async def health_check(self) -> bool:
        """Browser provider has zero external cloud dependencies and is always healthy."""
        return True

    def get_capabilities(self) -> dict[str, Any]:
        """Return capabilities supported by browser native Web Speech APIs."""
        return {
            "push_to_talk": True,
            "continuous": False,
            "voice_activity_detection": False,
            "streaming_audio": False,
            "synthesis": True,
            "bilingual_support": True,
            "supported_formats": ["audio/webm", "audio/wav"],
        }
