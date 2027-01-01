import argparse
from pathlib import Path

from .pipeline import BASE, generate
from .subtitles import Options, read, render


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["generate", "install"])
    p.add_argument("--input", type=Path)
    p.add_argument("--output", type=Path)
    for key, f in Options.model_fields.items():
        p.add_argument(
            "--" + key,
            default=f.default,
            **(
                {"action": argparse.BooleanOptionalAction}
                if f.annotation is bool
                else {"type": f.annotation}
            ),
        )
    a = vars(p.parse_args())
    src, out = a.pop("input"), a.pop("output")
    cmd = a.pop("command")
    opt = Options(**a)
    if cmd == "install":
        from faster_whisper.utils import download_model
        from huggingface_hub import hf_hub_download

        for filename in [
            "config.json",
            "tokenizer.json",
            "tokenizer_config.json",
            "special_tokens_map.json",
            "sentencepiece.bpe.model",
            "pytorch_model.bin",
        ]:
            hf_hub_download(BASE, filename)
        download_model(opt.whisper)
        return
    if (
        not src
        or not out
        or src.resolve() == out.resolve()
        or out.suffix not in [".srt", ".vtt"]
    ):
        p.error("Provide input and distinct .srt or .vtt output")
    rows = generate(src, opt)
    out.write_text(
        render(rows, out.suffix[1:], "en" if opt.transcript_only else "si"),
        encoding="utf8",
    )
    if len(read(out)) != len(rows):
        raise ValueError("Subtitle round trip failed")
    print("Validated", len(rows), "cues")


if __name__ == "__main__":
    main()
