"""Offline embedding, burning or converting a browser preview."""

import argparse
import subprocess
import tempfile
from pathlib import Path

from .subtitles import read, render


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["embed", "burn", "preview"])
    p.add_argument("video", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--subs", type=Path)
    a = p.parse_args()
    if a.output.exists():
        p.error("Use a new output file")
    with tempfile.TemporaryDirectory() as temp:
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", str(a.video.resolve())]
        if a.mode != "preview":
            if not a.subs:
                p.error("Specify --subs")
            Path(temp, "captions.srt").write_text(
                render(read(a.subs), "srt", "en"), encoding="utf8"
            )
        if a.mode == "embed":
            cmd += [
                "-i",
                "captions.srt",
                "-map",
                "0:v:0",
                "-map",
                "0:a?",
                "-map",
                "1:0",
                "-c",
                "copy",
                "-c:s",
                "mov_text",
                "-metadata:s:s:0",
                "language=sin",
            ]
        else:
            if a.mode == "burn":
                cmd += [
                    "-vf",
                    "subtitles=captions.srt:force_style='FontName=Noto Sans Sinhala'",
                ]
            cmd += [
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-movflags",
                "+faststart",
            ]
        subprocess.run(
            cmd + [str(a.output.resolve())], cwd=temp, timeout=21600, check=True
        )


if __name__ == "__main__":
    main()
