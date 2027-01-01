"""Review hints only. Do not inject unreviewed phrases into model output."""

import csv
from functools import lru_cache
from pathlib import Path

import regex


@lru_cache
def glossary():
    with Path(__file__).with_name("phrases.csv").open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def review(text):
    phrases = [
        row
        for row in glossary()
        if regex.search(r"(?i)(?<!\w)" + regex.escape(row["english"]) + r"(?!\w)", text)
    ]
    names = regex.findall(
        r"\b(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+|[A-Z]{2,})\b|[$£€]?\d+(?:[.,]\d+)?", text
    )
    return {
        "phrases": phrases,
        "entities": names,
        "incomplete": not bool(regex.search(r'[.!?…]["’]?$', text)),
        "sentences": regex.split(r"(?<=[.!?])\s+", text),
    }


def preserve(text, mapping):
    for name in sorted(mapping, key=len, reverse=True):
        text = regex.sub(
            r"(?<!\w)" + regex.escape(name) + r"(?!\w)",
            lambda m, name=name: mapping[name],
            text,
        )
    return text
