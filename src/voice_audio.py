"""Read-only, pinned Vietnamese PCM assets and interruptible local playback."""
import hashlib
import io
import json
from pathlib import Path
import threading
import time
from typing import Protocol
import wave

from .voice_policy import WORDS, POLICY

DIRECTORY = Path(__file__).resolve().parents[1] / "assets" / "audio" / "vi"
MANIFEST = "e1911f57aec0c0e40d68d9c6344cb061017bac15c9dbedb4e8bd97fc98c0a6ac"
RATE = 22050


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def prepare(parts, directory=DIRECTORY):
    raw = (directory / "manifest.json").read_bytes().replace(b"\r\n", b"\n")
    if digest(raw) != MANIFEST:
        raise ValueError("MANIFEST_HASH")
    manifest = json.loads(raw)
    if manifest["version"] != POLICY or set(manifest["files"]) != set(WORDS):
        raise ValueError("MANIFEST_VERSION")
    pcm = bytearray()
    for key in parts:
        item = manifest["files"][key]
        path = directory / (key + ".wav")
        if path.is_symlink() or path.stat().st_size > RATE * 60:
            raise ValueError("ASSET_SIZE")
        raw = path.read_bytes()
        if digest(raw) != item["sha256"] or item["text"] != WORDS[key]:
            raise ValueError("ASSET_HASH")
        with wave.open(io.BytesIO(raw), "rb") as src:
            n = src.getnframes()
            if (src.getparams()[:4] != (1, 2, RATE, item["frames"]) or
                    src.getcomptype() != "NONE" or not RATE // 10 <= n <= RATE * 30):
                raise ValueError("ASSET_FORMAT")
            frames = src.readframes(n)
            if len(frames) != n * 2:
                raise ValueError("ASSET_TRUNCATED")
            pcm.extend(frames)
    output = io.BytesIO()
    with wave.open(output, "wb") as dst:
        dst.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        dst.writeframes(pcm)
    return output.getvalue()


class AudioBackend(Protocol):
    def initialize(self): ...
    def play(self, wav, cancel, timeout, started, *, limit_ms=0): ...
    def close(self): ...


class LocalAudioBackend:
    health = "UNCHECKED"
    destination = "default"

    def initialize(self):
        import pygame
        self.mixer = pygame.mixer
        if not self.mixer.get_init():
            self.mixer.init()
        self.health = "READY"

    def play(self, wav, cancel, timeout, started, *, limit_ms=0):
        sound = self.mixer.Sound(file=io.BytesIO(wav))
        if cancel.is_set():
            return
        duration = sound.get_length()
        if limit_ms:
            duration = min(duration, limit_ms / 1000)
        channel = sound.play(maxtime=limit_ms)
        if channel is None:
            raise OSError("NO_CHANNEL")
        start = time.monotonic()
        try:
            started()
            while channel.get_busy():
                if cancel.wait(.025):
                    return
                if time.monotonic() - start > timeout:
                    raise TimeoutError()
            if time.monotonic() - start + .2 < duration:
                raise OSError("INTERRUPTED")
        finally:
            channel.stop()

    def close(self):
        # The siren shares the mixer and owns its lifetime.
        self.health = "CLOSED"


class MockAudioBackend:
    health = "MOCK"
    destination = "mock"

    def __init__(self, delay=.01):
        self.delay = delay
        self.starts = []
        self.playing = threading.Lock()

    def initialize(self):
        pass

    def play(self, wav, cancel, timeout, started, *, limit_ms=0):
        if not self.playing.acquire(False):
            raise RuntimeError("overlap")
        try:
            self.starts.append(time.time())
            started()
            if not cancel.wait(min(self.delay, timeout)) and self.delay > timeout:
                raise TimeoutError()
        finally:
            self.playing.release()

    def close(self):
        self.health = "CLOSED"
