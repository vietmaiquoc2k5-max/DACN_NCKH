"""Build offline using an already provisioned VieNeu CPU cache. No playback."""
import hashlib
import json
import os
from pathlib import Path
import sys
import wave

import numpy as np
import soxr
os.environ["HF_HUB_OFFLINE"] = "1"
from vieneu import Vieneu

sys.path.insert(0, str(Path.cwd()))
from src.voice_policy import WORDS, POLICY

VOICE = "Mỹ Duyên"
SOURCE = "https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo/tree/b5daee790bf7f94da74232259b4d8388dd2b80a7"
CODEC = "https://huggingface.co/OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX/tree/ceff0d0749bfb3fa2d61149794ec6feef0d1e1ae"


def build(dest, test_only=False):
    tts = Vieneu(device="cpu", backend="onnx", threads=1)
    if not any(VOICE in label for label, _ in tts.list_preset_voices()):
        raise RuntimeError("Missing preset")
    rate = 22050
    meta = dict(version=POLICY, generator="VieNeu 3.7.1 v3 Turbo FP32", voice=VOICE,
                source=SOURCE, codec=CODEC, license="Apache-2.0",
                text_source="FireWatch V1", approval="PENDING", files={})
    dest.mkdir(parents=True, exist_ok=False)
    for key, line in WORDS.items():
        spoken = line.replace("FireWatch", "Fire Watch")
        signal = tts.infer(spoken, voice=VOICE, temperature=.65, max_new_frames=500)
        signal = soxr.resample(signal, 48000, rate)
        peak = np.abs(signal).max()
        if not np.isfinite(signal).all() or not .01 < peak < 1.15:
            raise ValueError((key, peak))
        lead = .45 if key in ("test_audio", "warning_intro", "demo_intro", "multi_floor",
                             "general", "unknown_floor", "incident_update") else .03
        data = np.pad(signal * (24200 / peak), (int(rate*lead), int(rate*.13))).astype("<i2")
        path = dest / (key + ".wav")
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 2, rate, 0, "NONE", "NONE"))
            wav.writeframes(data.tobytes())
        meta["files"][key] = dict(text=line, spoken=spoken, frames=len(data), seconds=len(data)/rate,
                                  hz=rate, channels=1, peak=int(max(abs(data))),
                                  sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        print(key, round(len(data)/rate, 2), flush=True)
        if test_only:
            break
    output = json.dumps(meta, indent=2, ensure_ascii=False).encode("utf8")
    (dest / "manifest.json").write_bytes(output)
    print(hashlib.sha256(output).hexdigest())


if __name__ == "__main__":
    build(Path(sys.argv[1]), "--test-only" in sys.argv)
