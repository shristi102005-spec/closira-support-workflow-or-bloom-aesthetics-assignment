"""Text-to-speech voice agent for CLI and video narration."""

from __future__ import annotations

import asyncio
import logging
import subprocess
import sys
import tempfile
import time
from pathlib import Path

logger = logging.getLogger("support.voice")

DEFAULT_VOICE = "en-GB-SoniaNeural"  # Warm British English — fits Bloom Aesthetics SMB tone


class VoiceAgent:
    """Speaks assistant replies and narration using Edge TTS (pyttsx3 fallback)."""

    def __init__(self, voice: str = DEFAULT_VOICE, enabled: bool = True) -> None:
        self.voice = voice
        self.enabled = enabled
        self._edge_tts = False
        self._pyttsx3 = None

        if not enabled:
            return

        try:
            import edge_tts  # noqa: F401

            self._edge_tts = True
        except ImportError:
            try:
                import pyttsx3

                self._pyttsx3 = pyttsx3.init()
                self._pyttsx3.setProperty("rate", 165)
            except Exception as exc:
                logger.warning("No TTS backend available: %s", exc)
                self.enabled = False

    async def save_speech(self, text: str, output_path: Path) -> Path:
        """Generate speech audio file from text."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        clean = self._clean_for_speech(text)
        if not clean:
            return output_path

        if self._edge_tts:
            import edge_tts

            communicate = edge_tts.Communicate(clean, self.voice)
            await communicate.save(str(output_path))
            return output_path

        if self._pyttsx3 is not None:
            wav_path = output_path.with_suffix(".wav")
            self._pyttsx3.save_to_file(clean, str(wav_path))
            self._pyttsx3.runAndWait()
            return wav_path

        raise RuntimeError("No TTS backend available. Install edge-tts: pip install edge-tts")

    def speak(self, text: str) -> None:
        """Speak text aloud (blocking). Used by interactive CLI."""
        if not self.enabled or not text.strip():
            return

        suffix = ".mp3" if self._edge_tts else ".wav"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp_path = Path(tmp.name)

        try:
            asyncio.run(self.save_speech(text, tmp_path))
            self._play_file(tmp_path)
        finally:
            tmp_path.unlink(missing_ok=True)

    def _play_file(self, path: Path) -> None:
        """Play audio using ffmpeg + winsound (Windows) or pydub if available."""
        try:
            from pydub import AudioSegment
            from pydub.playback import play
            import imageio_ffmpeg

            AudioSegment.converter = imageio_ffmpeg.get_ffmpeg_exe()
            play(AudioSegment.from_file(str(path)))
            return
        except ImportError:
            pass
        except Exception as exc:
            logger.debug("pydub playback failed: %s", exc)

        try:
            import imageio_ffmpeg

            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as wav_tmp:
                wav_path = Path(wav_tmp.name)

            result = subprocess.run(
                [ffmpeg, "-y", "-i", str(path), str(wav_path)],
                capture_output=True,
                check=False,
            )
            if result.returncode != 0:
                logger.warning("ffmpeg audio conversion failed")
                return

            if sys.platform == "win32":
                import winsound

                winsound.PlaySound(str(wav_path), winsound.SND_FILENAME)
            else:
                subprocess.run(["aplay", str(wav_path)], check=False)
            wav_path.unlink(missing_ok=True)
        except Exception as exc:
            logger.warning("Could not play audio: %s", exc)

    @staticmethod
    def _clean_for_speech(text: str) -> str:
        """Strip formatting for natural speech."""
        lines = []
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("=") or not line:
                continue
            for prefix in ("You:", "Assistant:", ">>>", "Q:", "A:"):
                if line.startswith(prefix):
                    line = line[len(prefix) :].strip()
            lines.append(line)
        return " ".join(lines) if lines else text.strip()
