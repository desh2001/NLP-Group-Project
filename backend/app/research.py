"""Reproducible film-grouped experiments. Invoked from backend/."""

import argparse
import csv
import hashlib
import io
import json
import random
import time
from pathlib import Path

import regex

from .pipeline import BASE, ROOT, context, translator
from .subtitles import clean


def prepare(raw):
    movies = {}
    seen = set()
    duplicates = 0
    for i, r in enumerate(csv.DictReader(io.StringIO(raw)), 2):
        required = [
            "movie_id",
            "scene_id",
            "english_text",
            "sinhala_translation",
            "license",
            "source",
            "reviewed",
        ]
        if any(not (r.get(k) or "").strip() for k in required):
            raise ValueError(f"Missing required value at line {i}")
        if r["reviewed"].strip().lower() not in ("true", "1", "yes", "synthetic"):
            raise ValueError(f"Unreviewed row {i}")
        en, si = clean(r["english_text"]), clean(r["sinhala_translation"])
        if not regex.search("[a-zA-Z]", en) or not regex.search(r"\p{Sinhala}", si):
            raise ValueError(f"Language mismatch at {i}")
        if len(en) > 2000 or len(si) > 2000:
            raise ValueError(f"Long record {i}")
        key = en.casefold()
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        movies.setdefault(clean(r["movie_id"]).casefold(), {}).setdefault(
            r["scene_id"], []
        ).append(
            {
                "en": en,
                "si": si,
                "movie": r["movie_id"],
                "scene": r["scene_id"],
                "license": r["license"],
                "source": r["source"],
                "reviewed": r["reviewed"],
            }
        )
    ids = sorted(movies)
    if len(ids) < 3:
        raise ValueError("Need at least three distinct movies after deduplication")
    random.Random(42).shuffle(ids)
    n = max(1, round(len(ids) * 0.1))
    data = {}
    for split, group in [
        ("train", ids[2 * n :]),
        ("validation", ids[n : 2 * n]),
        ("test", ids[:n]),
    ]:
        rows = []
        for movie in group:
            for scene in movies[movie].values():
                texts = [r["en"] for r in scene]
                for i, r in enumerate(scene):
                    rows.append(dict(**r, context=context(texts, i)))
        data[split] = rows
    return data, dict(
        movies=len(ids), duplicates=duplicates, **{k: len(v) for k, v in data.items()}
    )


def scores(ref, hyp):
    from sacrebleu.metrics import BLEU, CHRF

    if not ref or len(ref) != len(hyp):
        raise ValueError("Need aligned nonempty pairs")
    return {
        "bleu": BLEU(tokenize="intl", effective_order=True)
        .corpus_score(hyp, [ref])
        .score,
        "chrf": CHRF().corpus_score(hyp, [ref]).score,
    }


def speech_scores(ref, hyp):
    from jiwer import cer, wer

    return {"wer": wer(ref, hyp), "cer": cer(ref, hyp)}


def timing(ref, hyp):
    matched = [(r, h) for r, h in zip(ref, hyp, strict=False)]
    if not matched:
        raise ValueError("No aligned cues")
    return {
        **{
            k + "_mae_ms": sum(abs(r[k] - h[k]) for r, h in matched) / len(matched)
            for k in ["start", "end"]
        },
        "missing_fraction": max(0, len(ref) - len(hyp)) / len(ref),
        "overlap_fraction": sum(
            a["end"] > b["start"] for a, b in zip(hyp, hyp[1:], strict=False)
        )
        / len(hyp),
    }


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")


def train(data, model, cfg, folder):
    import torch
    from peft import LoraConfig, get_peft_model
    from torch.utils.data import DataLoader
    from transformers import (
        AutoModelForSeq2SeqLM,
        AutoTokenizer,
        DataCollatorForSeq2Seq,
        set_seed,
    )

    set_seed(42)
    tok = AutoTokenizer.from_pretrained(
        BASE, src_lang="eng_Latn", tgt_lang="sin_Sinh", local_files_only=True
    )
    net = AutoModelForSeq2SeqLM.from_pretrained(BASE, local_files_only=True)
    net = get_peft_model(
        net,
        LoraConfig(
            task_type="SEQ_2_SEQ_LM",
            target_modules=["q_proj", "v_proj"],
            r=8,
            lora_alpha=16,
            lora_dropout=0.05,
        ),
    ).to(cfg["device"])

    def encode(r):
        x = tok(r["context" if model == "C" else "en"], text_target=r["si"])
        if len(x.input_ids) > 256 or len(x.labels) > 128:
            raise ValueError(
                "Length exceeds training limit. Review both B and C datasets."
            )
        return x

    collate = DataCollatorForSeq2Seq(tok, model=net, label_pad_token_id=-100)

    def batches(split):
        return DataLoader(
            [encode(r) for r in data[split]],
            batch_size=cfg["batch"],
            shuffle=split == "train",
            collate_fn=collate,
        )

    tr, va = batches("train"), batches("validation")
    optimizer = torch.optim.AdamW(
        (p for p in net.parameters() if p.requires_grad), lr=cfg["lr"]
    )
    best = float("inf")
    history = []
    stale = 0
    acc = cfg["accumulate"]
    for epoch in range(cfg["epochs"]):
        net.train()
        losses = []
        for i, b in enumerate(tr):
            loss = net(**b.to(cfg["device"])).loss
            if not torch.isfinite(loss):
                raise ValueError("Non-finite training loss")
            losses.append(loss.item())
            (loss / min(acc, len(tr) - i // acc * acc)).backward()
            if (i + 1) % acc == 0 or i + 1 == len(tr):
                optimizer.step()
                optimizer.zero_grad()
        net.eval()
        with torch.inference_mode():
            val = sum(net(**b.to(cfg["device"])).loss.item() for b in va) / len(va)
        history.append(
            {"epoch": epoch + 1, "train": sum(losses) / len(losses), "validation": val}
        )
        print(history[-1])
        dump(folder / "history.json", history)
        if val < best:
            stale = 0
            best = val
            net.save_pretrained(folder, safe_serialization=True)
            dump(
                folder / "trained.json",
                {
                    "model": model,
                    "base": BASE,
                    "config": cfg,
                    "epoch": epoch + 1,
                    "seed": 42,
                },
            )
        else:
            stale += 1
            if stale >= 2:
                break


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["prepare", "train", "evaluate", "plot"])
    p.add_argument("--csv", type=Path, default=Path("../machine-learning/sample.csv"))
    p.add_argument("--config", type=Path, default=Path("../machine-learning/cpu.json"))
    p.add_argument("--model", choices=list("ABC"), default="A")
    a = p.parse_args()
    data, stats = prepare(a.csv.read_text(encoding="utf-8-sig"))
    print(stats)
    cfg = json.loads(a.config.read_text())
    out = ROOT / "runs" / hashlib.sha256(a.csv.read_bytes()).hexdigest()[:16]
    if a.command == "prepare":
        dump(out / "splits.json", data)
        print(out)
    elif a.command == "train":
        if a.model == "A":
            p.error("Baseline is frozen")
        folder = ROOT / "models" / a.model
        folder.mkdir(parents=True, exist_ok=False)
        train(data, a.model, cfg, folder)
        dump(folder / "dataset.json", {"id": out.name})
    elif a.command == "evaluate":
        if (
            a.model != "A"
            and json.loads((ROOT / "models" / a.model / "dataset.json").read_text())[
                "id"
            ]
            != out.name
        ):
            raise ValueError("Adapter trained on another dataset")
        net = translator(a.model, cfg["device"])
        test = data["test"]
        start = time.perf_counter()
        pred = [
            net.translate([r["context" if a.model == "C" else "en"]], 4)[0]
            for r in test
        ]
        seconds = time.perf_counter() - start
        report = dict(
            model=a.model,
            test=out.name,
            seconds=seconds,
            per_second=len(test) / seconds,
            **scores([r["si"] for r in test], pred),
            errors=[dict(**r, prediction=s) for r, s in zip(test, pred, strict=False)],
        )
        dump(out / a.model / "report.json", report)
        print(out / a.model / "report.json")
    else:
        import matplotlib.pyplot as plt

        reports = [
            json.loads(path.read_text(encoding="utf8"))
            for path in sorted(out.glob("*/report.json"))
        ]
        if not reports:
            raise ValueError("Evaluate at least one model first")
        fig, axes = plt.subplots(1, 3, figsize=(12, 4))
        for ax, key in zip(axes, ["bleu", "chrf", "seconds"], strict=False):
            ax.bar([r["model"] for r in reports], [r[key] for r in reports])
            ax.set_title(key)
        fig.savefig(out / "comparison.png")


if __name__ == "__main__":
    main()
