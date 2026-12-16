"""CPU benchmark using the public-domain JFK inaugural excerpt and deterministic variants."""

import asyncio
import json
import platform
import re
import tempfile
import time
import wave
from dataclasses import replace
from pathlib import Path

import jiwer
import numpy as np

from april.backends import LocalBackends
from april.config import load_config

REFERENCE = "and so my fellow americans ask not what your country can do for you ask what you can do for your country"


def normalize(s):
    return " ".join(re.findall("[a-z]+", s.lower()))


def samples(root):
    with wave.open(".tools/whisper.cpp/samples/jfk.wav") as f:
        assert (f.getframerate(), f.getnchannels(), f.getsampwidth()) == (16000, 1, 2)
        data = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2")
    for label, signal, ref in [
        ("clean", data, REFERENCE),
        ("repeat", np.tile(data, 2), REFERENCE + " " + REFERENCE),
        (
            "noisy",
            np.clip(
                data + np.random.default_rng(42).normal(0, 450, len(data)),
                -32768,
                32767,
            ),
            REFERENCE,
        ),
    ]:
        path = root / (label + ".wav")
        with wave.open(str(path), "wb") as f:
            f.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            f.writeframes(signal.astype("<i2").tobytes())
        yield path, len(signal) / 16000, ref


async def run(root, config=None):
    c = config or load_config()
    if c.whisper_cli == "whisper-cli":
        c = replace(c, whisper_cli=".tools/whisper.cpp/build/bin/whisper-cli")
    if c.piper_cli == "piper":
        c = replace(c, piper_cli=".venv/bin/piper")
    if not all(Path(p).is_file() for p in (c.stt_model, c.voice, c.voice + ".json")):
        raise SystemExit(
            "Missing Whisper or Piper model files. See benchmarks/README.md."
        )
    backend = LocalBackends(c)
    cpu = next(
        (
            s.split(":")[-1].strip()
            for s in Path("/proc/cpuinfo").read_text().splitlines()
            if s.startswith("model name")
        ),
        platform.machine(),
    )
    print(
        json.dumps(
            {
                "cpu": cpu,
                "threads": 4,
                "whisper": Path(c.stt_model).name,
                "piper": Path(c.voice).name,
                "model": c.model,
                "gpu": "CPU setup for speech, Ollama placement unknown",
            }
        )
    )
    for path, seconds, ref in samples(root):
        start = time.perf_counter()
        text = await backend.transcribe(path)
        stt = time.perf_counter() - start
        if c.rag_mode == "legacy":
            reply = await backend.respond(text)
        else:
            from april.agent import workflow

            result = await workflow(c).ainvoke({"query": text})
            reply = result["result"].answer
        tick = time.perf_counter()
        await backend.synthesize(reply, root / "answer.wav")
        end = time.perf_counter()
        with wave.open(str(root / "answer.wav")) as audio:
            generated = audio.getnframes() / audio.getframerate()
        print(
            json.dumps(
                {
                    "case": path.stem,
                    "duration": seconds,
                    "wer": jiwer.wer(ref, normalize(text)),
                    "cer": jiwer.cer(ref, normalize(text)),
                    "stt": stt,
                    "rtf": stt / seconds,
                    "tts": end - tick,
                    "tts_rtf": (end - tick) / generated,
                    "generated_s": generated,
                    "total": end - start,
                }
            )
        )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        asyncio.run(run(Path(tmp)))
