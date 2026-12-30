"""Wyoming speech-to-text server in front of whisper-server.

Based on https://github.com/ser/wyoming-whisper-api-client (MIT),
license text in /usr/share/doc/whisper_cpp/THIRD_PARTY.md.
"""
import asyncio
import json
import logging
import math
import os
import time
import wave
from datetime import datetime
from functools import partial
from io import BytesIO
from pathlib import Path

import httpx
from wyoming.asr import Transcript
from wyoming.audio import AudioChunk, AudioChunkConverter, AudioStop
from wyoming.event import Event
from wyoming.info import AsrModel, AsrProgram, Attribution, Describe, Info
from wyoming.server import AsyncEventHandler, AsyncServer

import filters
import models

_LOGGER = logging.getLogger(__name__)
API = "http://127.0.0.1:8910/inference"
RECORDINGS = Path("/data/recordings")
MAX_RECORDINGS = 500
BYTES_PER_SECOND = 32000  # 16 kHz, 16 bit, mono


def audio_ctx(seconds: float, minimum: int) -> int:
    """Encoder window for this clip (50 per second), 0 is the full 30 s window."""
    return min(1500, max(minimum, math.ceil(seconds * 50) + 32)) if minimum else 0


def save(wav: bytes) -> None:
    RECORDINGS.mkdir(mode=0o700, exist_ok=True)
    path = RECORDINGS / f"{datetime.now():%Y%m%d_%H%M%S_%f}.wav"
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as file:
        file.write(wav)
    for old in sorted(RECORDINGS.glob("*.wav"))[:-MAX_RECORDINGS]:
        old.unlink()


class Recognizer:
    def __init__(self, options: dict, client: httpx.AsyncClient) -> None:
        self.options = options
        self.client = client
        self.language = options["language"]
        self.prompt = options.get("prompt") or ""
        self.min_ctx = models.min_audio_ctx(options)
        # The original models take some short German commands for another language
        self.only_german = models.model_name(options).endswith("-de")

    async def ask(self, wav: bytes, seconds: float, **fields: str) -> dict:
        """One recognition. Fields overrule the defaults."""
        data = {
            "language": self.language,
            "prompt": self.prompt,
            "temperature": "0.0",
            "temperature_inc": "0.2",
            "response_format": "json",
            "audio_ctx": str(audio_ctx(seconds, self.min_ctx)),
            # Stops repetition loops. German needs up to 8 tokens per second, other scripts far more
            "max_tokens": str(int(seconds * (8 if self.language == "de" else 30)) + 16),
            **fields,
        }
        response = await self.client.post(API, files={"file": ("audio.wav", wav)}, data=data)
        response.raise_for_status()
        result = response.json()
        if "text" not in result:
            raise RuntimeError(f"whisper-server: {result}")
        return result

    async def recognize(self, wav: bytes, seconds: float) -> str:
        if not self.options["noise_filter"]:
            return (await self.ask(wav, seconds))["text"].strip()
        if not await filters.has_speech(wav):
            _LOGGER.info("No speech, ignored")
            return ""
        return await filters.recognize(partial(self.ask, wav, seconds), self.language, self.prompt, self.only_german)


class Handler(AsyncEventHandler):
    def __init__(self, info: Info, recognizer: Recognizer, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.info = info
        self.recognizer = recognizer
        self.audio = bytearray()
        self.converter = AudioChunkConverter(rate=16000, width=2, channels=1)

    async def handle_event(self, event: Event) -> bool:
        if AudioChunk.is_type(event.type):
            self.audio += self.converter.convert(AudioChunk.from_event(event)).audio
            return True
        if Describe.is_type(event.type):
            await self.write_event(self.info.event())
            return True
        if not AudioStop.is_type(event.type):
            return True

        options = self.recognizer.options
        with BytesIO() as buffer:
            with wave.open(buffer, "wb") as file:
                file.setparams((1, 2, 16000, 0, "NONE", "NONE"))
                file.writeframes(self.audio)
            wav = buffer.getvalue()
        if options["save_audio"]:
            try:
                await asyncio.to_thread(save, wav)
            except OSError:
                _LOGGER.exception("Could not save the recording")
        seconds = len(self.audio) / BYTES_PER_SECOND
        start = time.monotonic()
        text = await self.recognizer.recognize(wav, seconds) if self.audio else ""
        elapsed = int((time.monotonic() - start) * 1000)
        _LOGGER.info("%.1f s of audio in %d ms: %s", seconds, elapsed, text)
        await self.write_event(Transcript(text=text).event())
        if url := options.get("report_url"):
            try:
                await self.recognizer.client.post(url, json={"stt_ms": elapsed}, timeout=2)
            except httpx.HTTPError as err:
                _LOGGER.warning("Report failed: %r", err)
        return False


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    options = json.loads(models.OPTIONS.read_text())
    name = models.model_name(options)
    author = Attribution(name="gitze", url="https://github.com/gitze/ha-whisper-cpp-tuned")
    info = Info(asr=[AsrProgram(
        name="whisper.cpp tuned", description="Whisper.cpp Tuned", attribution=author, installed=True, version=None,
        models=[AsrModel(name=name, description=name, attribution=author, installed=True, version=None, languages=[options["language"]])],
    )])

    # The model may still be downloading. An open port means: ready
    while True:
        try:
            _, writer = await asyncio.open_connection("127.0.0.1", 8910)
            writer.close()
            break
        except OSError:
            await asyncio.sleep(0.5)
    async with httpx.AsyncClient(timeout=120) as client:
        _LOGGER.info("Ready with model %s", name)
        await AsyncServer.from_uri("tcp://0.0.0.0:10300").run(partial(Handler, info, Recognizer(options, client)))


if __name__ == "__main__":
    asyncio.run(main())
