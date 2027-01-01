import json
import os
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Protocol

from .language import review
from .subtitles import clean, issues, optimize, read

ROOT = Path(os.getenv("STORAGE", "storage")).resolve()
BASE = "facebook/nllb-200-distilled-600M"
FORMATS = [
    ".mp4",
    ".mkv",
    ".avi",
    ".mov",
    ".webm",
    ".wav",
    ".mp3",
    ".m4a",
    ".flac",
    ".ogg",
    ".srt",
    ".vtt",
]


def probe(path):
    if path.suffix.lower() not in FORMATS:
        raise ValueError("Unsupported file type")
    if path.suffix.lower() in (".srt", ".vtt"):
        if path.stat().st_size > 10_000_000:
            raise ValueError("Subtitle limit 10 MB")
        cues = read(path)
        return {
            "duration": cues[-1]["end"] / 1000,
            "tracks": [],
            "video": None,
            "count": len(cues),
        }
    raw = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-format_whitelist",
            "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,wav,mp3,ogg,flac",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        timeout=45,
        check=True,
    )
    info = json.loads(raw.stdout)
    if not set(info["format"]["format_name"].split(",")) & {
        "mov",
        "mp4",
        "matroska",
        "webm",
        "avi",
        "wav",
        "mp3",
        "ogg",
        "flac",
    }:
        raise ValueError("Unsupported container")
    streams = info["streams"]
    tracks = [
        {"codec": s["codec_name"], "language": s.get("tags", {}).get("language", "?")}
        for s in streams
        if s["codec_type"] == "audio"
    ]
    video = next(
        (
            f"{s['codec_name']} {s.get('width')}×{s.get('height')}"
            for s in streams
            if s["codec_type"] == "video"
        ),
        None,
    )
    duration = float(info["format"].get("duration", 0))
    if not tracks or not 0 < duration <= 21600:
        raise ValueError("Expected audio and duration up to six hours")
    return {"duration": duration, "tracks": tracks, "video": video}


def extract(path, wav, track):
    return [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-protocol_whitelist",
        "file",
        "-format_whitelist",
        "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,wav,mp3,ogg,flac",
        "-i",
        str(path),
        "-map",
        f"0:a:{track}",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "pcm_s16le",
        str(wav),
    ]


def run_media(cmd, tick):
    with tempfile.TemporaryFile() as log, subprocess.Popen(cmd, stderr=log) as p:
        try:
            for _ in range(3600):
                try:
                    if p.wait(1):
                        log.seek(0)
                        raise ValueError(log.read(500).decode(errors="replace"))
                    return
                except subprocess.TimeoutExpired:
                    tick()
            raise TimeoutError("FFmpeg timeout")
        finally:
            if p.poll() is None:
                p.kill()


def context(texts, i):
    return (
        "previous: "
        + " ".join(texts[max(0, i - 2) : i])
        + " current: "
        + texts[i]
        + " next: "
        + " ".join(texts[i + 1 : i + 3])
    )


class TranslationProvider(Protocol):
    def translate(self, texts: list[str], beams: int) -> list[str]: ...


def device(name):
    import torch

    if name == "auto":
        return (
            "cuda"
            if torch.cuda.is_available()
            and torch.cuda.mem_get_info()[0] > 4_000_000_000
            else "cpu"
        )
    if name == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA unavailable in this PyTorch installation")
    return name


class NLLB:
    def __init__(self, model, dev):
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        self.tok = AutoTokenizer.from_pretrained(
            BASE, src_lang="eng_Latn", tgt_lang="sin_Sinh", local_files_only=True
        )
        self.net = AutoModelForSeq2SeqLM.from_pretrained(BASE, local_files_only=True)
        if model != "A":
            from peft import PeftModel

            adapter = ROOT / "models" / model
            if not (adapter / "trained.json").exists():
                raise ValueError("Trained adapter missing")
            self.net = PeftModel.from_pretrained(
                self.net, str(adapter), local_files_only=True
            )
        self.net.to(dev).eval()

    def translate(self, texts, beams):
        import torch

        x = self.tok(texts, padding=True, return_tensors="pt").to(self.net.device)
        if x.input_ids.size(1) > 512:
            raise ValueError(
                "Input exceeds 512 tokens. Split dialogue before translation."
            )
        with torch.inference_mode():
            y = self.net.generate(
                **x,
                forced_bos_token_id=self.tok.convert_tokens_to_ids("sin_Sinh"),
                num_beams=beams,
                max_new_tokens=512,
            )
        if y.shape[1] >= 513:
            raise ValueError("Generation reached token limit. Split dialogue.")
        return [clean(t) for t in self.tok.batch_decode(y, skip_special_tokens=True)]


@lru_cache(1)
def translator(model, dev):
    return NLLB(model, dev)


def transcribe(path, meta, opt, tick, dev):
    from faster_whisper import WhisperModel

    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "audio.wav"
        run_media(extract(path, wav, opt.track), lambda: tick("Extracting", 3))
        tick("Loading Whisper", 5)
        net = WhisperModel(
            opt.whisper,
            device=dev,
            compute_type="int8" if dev == "cpu" else "float16",
            local_files_only=True,
        )
        import wave

        import numpy as np

        rows = []
        peaks = np.zeros(320)
        with wave.open(str(wav)) as stream:
            while stream.tell() < stream.getnframes():
                offset = stream.tell() / 16000
                samples = np.frombuffer(
                    stream.readframes(300 * 16000), dtype="<i2"
                ).astype(np.float32)
                samples /= 32768
                if stream.tell() < stream.getnframes():
                    # Cut in the quietest 100ms of the last five seconds.
                    end = (
                        len(samples)
                        - 80000
                        + 1600
                        * int(
                            np.argmin(np.abs(samples[-80000:]).reshape(50, -1).mean(1))
                        )
                        + 800
                    )
                    stream.setpos(stream.tell() - len(samples) + end)
                    samples = samples[:end]
                first = int(offset * 16000 * len(peaks) / stream.getnframes())
                last = max(
                    first + 1, round(stream.tell() * len(peaks) / stream.getnframes())
                )
                for k, part in enumerate(np.array_split(samples, last - first), first):
                    if part.size:
                        peaks[k] = max(peaks[k], float(np.max(np.abs(part))))
                tick("Transcribing", 5 + int(40 * offset / meta["duration"]))
                segments, _ = net.transcribe(
                    samples,
                    language="en",
                    vad_filter=opt.vad,
                    word_timestamps=opt.words,
                    beam_size=opt.beams,
                )
                for s in segments:
                    tick(
                        "Transcribing",
                        5 + int(40 * min(1, (offset + s.end) / meta["duration"])),
                    )
                    if not clean(s.text):
                        continue
                    start = round(1000 * (s.start + offset))
                    if (
                        rows
                        and rows[-1]["en"] == clean(s.text)
                        and rows[-1]["start"] == start
                    ):
                        continue
                    rows.append(
                        {
                            "source": len(rows) + 1,
                            "start": start,
                            "end": round(1000 * (s.end + offset)),
                            "en": clean(s.text),
                            "raw": s.text,
                            "avg_logprob": s.avg_logprob,
                            "no_speech_prob": s.no_speech_prob,
                            "words": [
                                {
                                    "word": w.word,
                                    "start_ms": round((w.start + offset) * 1000),
                                    "end_ms": round((w.end + offset) * 1000),
                                    "probability": float(w.probability),
                                }
                                for w in s.words or []
                            ],
                        }
                    )
        if not rows:
            raise ValueError("No English speech detected")
        rows[0]["peaks"] = peaks.round(4).tolist()
        return rows


def generate(
    path, opt, tick=lambda *a: print(*a), provider: TranslationProvider | None = None
):
    meta = probe(path)
    dev = device(opt.device) if not provider and opt.device != "cpu" else "cpu"
    rows = transcribe(path, meta, opt, tick, dev) if meta["tracks"] else read(path)
    for r in rows:
        r["review"] = review(r["en"])
    if opt.transcript_only:
        for r in rows:
            r.update(si="", original=r["en"], warnings=["Needs translation"])
        return rows
    tick("Loading translation model", 46)
    provider = provider or translator(opt.model, dev)
    texts = [r["en"] for r in rows]
    inputs = (
        [context(texts, i) for i in range(len(rows))] if opt.model == "C" else texts
    )
    cache = {}
    for i in range(0, len(rows), opt.batch):
        tick(f"Translating {i}/{len(rows)}", 47 + int(50 * i / len(rows)))
        batch = list(
            dict.fromkeys(t for t in inputs[i : i + opt.batch] if t not in cache)
        )
        if batch:
            cache.update(zip(batch, provider.translate(batch, opt.beams), strict=True))
    for r, t in zip(rows, inputs, strict=False):
        r.update(
            si=cache[t],
            machine=cache[t],
            original=r["en"],
            original_start=r["start"],
            original_end=r["end"],
        )
    tick("Checking subtitles", 98)
    result = optimize(
        rows, opt, round(meta["duration"] * 1000) if meta["tracks"] else None
    )
    issues(result, opt)
    return result
