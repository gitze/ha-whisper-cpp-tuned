"""Whisper invents text for noise, music and silence. These checks drop it, but never lose a command when a check itself fails."""
import asyncio
import difflib
import logging
import re
import tempfile
from collections.abc import Awaitable, Callable

_LOGGER = logging.getLogger(__name__)
VAD = "/opt/whisper.cpp/whisper-vad-speech-segments"
VAD_MODEL = "/usr/share/silero-vad.bin"


def words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, " ".join(words(a)), " ".join(words(b))).ratio()


async def has_speech(wav: bytes) -> bool:
    """Voice activity detection, about 10 ms."""
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav") as file:
            file.write(wav)
            file.flush()
            # 0.7: 0.5 takes the start tone of a voice satellite for speech. 100/200 ms: the defaults miss single words like "Stopp"
            process = await asyncio.create_subprocess_exec(
                VAD, "-vm", VAD_MODEL, "-vt", "0.7", "-vspd", "100", "-vp", "200", "-t", "2", "-f", file.name,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
            out, _ = await process.communicate()
    except OSError:
        _LOGGER.exception("Voice activity detection failed")
        return True
    return b"Detected 0 speech segments" not in out


async def recognize(ask: Callable[..., Awaitable[dict]], language: str, prompt: str, only_german: bool) -> str:
    text = await _german(ask) if only_german else (await ask())["text"]
    return await _without_prompt_echo(ask, text.strip(), prompt, language)


async def _german(ask: Callable[..., Awaitable[dict]]) -> str:
    """Drop text when the audio is not German, for example singing or a TV."""
    # no_language_probabilities: otherwise the server detects the language a second time
    result = await ask(language="auto", response_format="verbose_json", no_language_probabilities="true")
    text = result["text"]
    if result.get("language", "german") == "german" or not text.strip():
        return text
    try:
        forced = await ask(response_format="verbose_json")
    except Exception:
        _LOGGER.exception("Language check failed")
        return text
    german, probabilities = forced["text"], forced.get("language_probabilities") or {}
    share = probabilities.get("de", 0) / max(probabilities.values()) if probabilities else 1.0
    if german.strip() and (similarity(german, text) < 0.3 or share < 0.03):
        _LOGGER.info("Not German (%s), ignored: %s", result["language"], german.strip())
        return ""
    return german


async def _without_prompt_echo(ask: Callable[..., Awaitable[dict]], text: str, prompt: str, language: str) -> str:
    """With noise, Whisper likes to repeat the prompt."""
    known = words(prompt)
    said = [word for word in words(text) if not (language == "de" and word == "und")]  # Whisper adds "und" to lists
    if not said:
        return ""
    # From 4 words in any order, the last one may be cut off. 3 words only in sequence, they can be a real answer
    shuffled = len(said) >= 4 and set(said[:-1]) <= set(known) and any(word.startswith(said[-1]) for word in known)
    if shuffled or len(said) >= 3 and f" {' '.join(said)} " in f" {' '.join(known)} ":
        _LOGGER.info("Repeated prompt, ignored: %s", text)
        return ""
    if not set(words(text)) <= set(known):
        return text
    # Only words from the prompt: they must also be heard without it
    try:
        plain = words((await ask(prompt=""))["text"])
    except Exception:
        _LOGGER.exception("Check without prompt failed")
        return text
    invented_music = language == "de" and words(text) == ["musik"] and plain == ["musik", "ein"]
    heard = any(difflib.SequenceMatcher(None, a, b).ratio() >= 0.7 for a in words(text) for b in plain)
    if invented_music or not heard:
        _LOGGER.info("Not heard without the prompt, ignored: %s", text)
        return ""
    return text
