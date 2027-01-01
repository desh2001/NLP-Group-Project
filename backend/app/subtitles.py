import csv
import io
import json
import unicodedata

import pysubs2
import regex
from pydantic import BaseModel, Field


class Options(BaseModel):
    transcript_only: bool = False
    whisper: str = Field(
        default="small.en", pattern=r"^((tiny|base|small|medium)\.en|small|large-v3)$"
    )
    device: str = Field(default="cpu", pattern="^(auto|cpu|cuda)$")
    model: str = Field(default="A", pattern="^[ABC]$")
    track: int = Field(default=0, ge=0)
    vad: bool = True
    words: bool = True
    batch: int = Field(default=2, ge=1, le=16)
    beams: int = Field(default=4, ge=1, le=10)
    width: int = Field(default=40, ge=10, le=100)
    lines: int = Field(default=2, ge=1, le=4)
    gap: int = Field(default=100, ge=0, le=2000)
    minimum: int = Field(default=1000, ge=100, le=7000)
    maximum: int = Field(default=7000, ge=1000, le=15000)
    speed: int = Field(default=17, ge=1, le=60)
    delay: int = Field(default=0, ge=-600000, le=600000)


def clean(s):
    return regex.sub(
        r"\s+([,.!?])", r"\1", " ".join(unicodedata.normalize("NFC", s).split())
    )


def units(s):
    return regex.findall(r"\X", s)


def read(path):
    events = pysubs2.load(
        str(path), encoding="utf-8-sig", format_=path.suffix[1:].lower()
    )
    rows = [
        {"start": e.start, "end": e.end, "en": clean(e.plaintext), "source": i}
        for i, e in enumerate(events, 1)
        if clean(e.plaintext)
    ]
    if not rows or any(r["end"] <= r["start"] for r in rows):
        raise ValueError("Invalid or empty subtitles")
    return sorted(rows, key=lambda r: r["start"])


def wrap(s, width):
    result = []
    rest = units(clean(s))
    while rest:
        n = min(len(rest), width)
        if len(rest) > width:
            n = next((i for i in range(width, 0, -1) if rest[i] == " "), width)
        line = "".join(rest[:n]).strip()
        if line:
            result.append(line)
        rest = rest[n:]
        while rest and rest[0] == " ":
            rest.pop(0)
    return result


def optimize(rows, opt, limit=None):
    if opt.minimum > opt.maximum:
        raise ValueError("Minimum exceeds maximum")
    out = []
    for i, r in enumerate(rows):
        lines = wrap(r["si"], opt.width)
        if not lines:
            raise ValueError("Empty translation")
        pieces = [
            "\n".join(lines[k : k + opt.lines]) for k in range(0, len(lines), opt.lines)
        ]
        start = max(0, r["start"] + opt.delay, out[-1]["end"] + opt.gap if out else 0)
        stop = r["end"] + opt.delay
        ceiling = (
            rows[i + 1]["start"] + opt.delay - opt.gap if i + 1 < len(rows) else limit
        )
        stop = max(
            stop, start + len(pieces) * opt.minimum + (len(pieces) - 1) * opt.gap
        )
        if ceiling is not None:
            stop = min(stop, ceiling)
        duration = (stop - start + opt.gap) // len(pieces) - opt.gap
        if duration <= 0:
            raise ValueError(
                f"Timing conflict at cue {i + 1}. Reduce gap or adjust source timing."
            )
        words = r["en"].split()
        for k, p in enumerate(pieces):
            a = start + k * (duration + opt.gap)
            out.append(
                {
                    **r,
                    "start": a,
                    "end": a + min(duration, opt.maximum),
                    "si": p,
                    "en": " ".join(
                        words[
                            k * len(words) // len(pieces) : (k + 1)
                            * len(words)
                            // len(pieces)
                        ]
                    ),
                }
            )
    return out


def issues(rows, opt):
    for i, r in enumerate(rows):
        d = r["end"] - r["start"]
        if d <= 0 or r["start"] < 0 or i and r["start"] < rows[i - 1]["end"]:
            raise ValueError(f"Invalid timing or overlap at cue {i + 1}")
        s = r["si"]
        cps = len(units(clean(s))) * 1000 / d
        flags = []
        if not s.strip():
            flags.append("Needs translation")
        if cps > opt.speed:
            flags.append("Fast")
        if not opt.minimum <= d <= opt.maximum:
            flags.append("Duration")
        if regex.search("[a-zA-Z]", s):
            flags.append("English")
        if i and rows[i - 1]["si"] == s:
            flags.append("Repeated")
        if len(s.splitlines()) > opt.lines or any(
            len(units(x)) > opt.width for x in s.splitlines()
        ):
            flags.append("Long")
        r.update(warnings=flags, cps=round(cps, 2))


def render(rows, fmt="srt", lang="si"):
    if fmt == "json":
        return json.dumps(rows, ensure_ascii=False, indent=2)
    if fmt == "csv":
        f = io.StringIO()
        w = csv.writer(f)
        w.writerow(["start_ms", "end_ms", "en", "si"])
        for r in rows:
            w.writerow(
                [
                    r["start"],
                    r["end"],
                    *[
                        ("'" + s if s.lstrip().startswith(("=", "+", "-", "@")) else s)
                        for s in (r["en"], r["si"])
                    ],
                ]
            )
        return f.getvalue()
    subs = pysubs2.SSAFile()
    for r in rows:
        s = r["en"] + "\n" + r["si"] if lang == "both" else r[lang]
        if not s.strip():
            continue
        e = pysubs2.SSAEvent(start=r["start"], end=r["end"])
        e.plaintext = s
        subs.append(e)
    if fmt == "txt":
        return "\n".join(e.plaintext for e in subs)
    return subs.to_string(fmt)
