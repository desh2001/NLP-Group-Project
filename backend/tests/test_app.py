import os
import subprocess
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

tmp = tempfile.TemporaryDirectory()
os.environ.update(
    STORAGE=tmp.name, DATABASE_URL=f"sqlite:///{tmp.name}/test.db", REDIS_URL=""
)
from app import main, tasks
from app.pipeline import context, extract, generate, probe
from app.research import prepare, scores, speech_scores, timing
from app.subtitles import Options, clean, issues, read, render, units

sample = "1\n00:00:01,000 --> 00:00:03,000\nHello!\n"
csv = Path("../machine-learning/sample.csv").read_text(encoding="utf8")


class Fixture:
    def translate(self, texts, beams):
        return ["ආයුබෝවන්!"] * len(texts)


def test_normalize():
    assert clean(" I  can't go ! ") == "I can't go!"
    assert clean("මම එන්නම්") == "මම එන්නම්"
    assert len(units("කා")) == 1
    assert context(list("abcdef"), 2) == "previous: a b current: c next: d e"


@pytest.mark.parametrize("fmt", ["srt", "vtt"])
def test_subtitles(tmp_path, fmt):
    path = tmp_path / "a.srt"
    path.write_text(sample)
    rows = generate(path, Options(delay=200), provider=Fixture())
    dest = path.with_suffix("." + fmt)
    dest.write_text(render(rows, fmt), encoding="utf8")
    assert read(dest)[0]["start"] == 1200
    assert read(dest)[0]["en"] == "ආයුබෝවන්!"
    with pytest.raises(ValueError):
        issues(rows * 2, Options())
    assert rows[0]["cps"] > 0


def test_media(tmp_path):
    src = tmp_path / "clip.wav"
    out = tmp_path / "out.wav"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc", "-t", "1", str(src)],
        check=True,
    )
    assert probe(src)["tracks"]
    subprocess.run(extract(src, out, 0), check=True)
    assert probe(out)["tracks"][0]["codec"] == "pcm_s16le"


def test_research():
    data, stats = prepare(csv)
    assert stats["movies"] == 10
    assert not {r["movie"] for r in data["train"]} & {r["movie"] for r in data["test"]}
    assert scores(["ඔයා කොහෙද"], ["ඔයා කොහෙද"])["chrf"] == pytest.approx(100)
    assert speech_scores("take it", "take")["wer"] == 0.5
    assert (
        timing([{"start": 1, "end": 2}], [{"start": 2, "end": 3}])["start_mae_ms"] == 1
    )


def test_api(monkeypatch):
    monkeypatch.setattr(main, "dispatch", tasks.process.run)
    c = TestClient(main.app)
    d = TestClient(main.app)
    api = "/api/v1"
    url = api + "/projects"
    assert c.get(url).status_code == 401
    auth = {"email": "user@example.org", "password": "123456789abcdef"}
    for client, email in [(c, auth["email"]), (d, "other@example.org")]:
        assert client.post(
            api + "/auth/register", json={**auth, "email": email}
        ).is_success
    assert c.post(api + "/auth/login", json=auth).is_success
    assert c.post(api + "/auth/refresh").is_success
    assert c.post(
        api + "/datasets/import", files={"file": ("pairs.csv", csv)}
    ).is_success
    assert (
        c.post(url, files={"file": ("bad.exe", "")}, data={"name": "a"}).status_code
        == 415
    )
    p = c.post(url, files={"file": ("clip.srt", sample)}, data={"name": "a"}).json()
    url += "/" + p["id"]
    assert d.get(url).status_code == 404
    assert d.get(url + "/media").status_code == 404

    def fail(*a):
        raise RuntimeError("test failure")

    monkeypatch.setattr(tasks, "generate", fail)
    j = c.post(url + "/process", json={}).json()
    assert j["state"] == "FAILED"
    monkeypatch.setattr(tasks, "generate", lambda *a: generate(*a, provider=Fixture()))
    assert c.post(api + "/jobs/" + j["id"] + "/retry").json()["state"] == "COMPLETED"
    r = c.get(url + "/subtitles").json()
    r["rows"][0]["si"] = "හෙලෝ"
    assert c.put(url + "/subtitles", json=r).json()["rows"][0]["machine"] == "ආයුබෝවන්!"
    assert c.put(url + "/subtitles", json=r).status_code == 409
    assert "හෙලෝ" in c.get(url + "/export").text
    assert d.get(url + "/export").status_code == 404
    assert c.delete(url).is_success
    assert c.post(api + "/auth/logout").is_success
    assert c.get(url).status_code == 401


@pytest.mark.skipif(
    not os.environ.get("REAL_VIDEO"), reason="Set REAL_VIDEO to authorized English clip"
)
def test_real_video():
    rows = generate(
        Path(os.environ["REAL_VIDEO"]),
        Options(whisper=os.getenv("WHISPER", "small.en")),
    )
    assert any("\u0d80" <= ch <= "\u0dff" for ch in render(rows))


def teardown_module():
    main.engine.dispose()
    tmp.cleanup()


def test_language_and_splitting():
    from app.language import preserve, review
    from app.subtitles import optimize

    assert review("Hang on, Alice Brown!")["phrases"]
    assert "Alice Brown" in review("Hang on, Alice Brown!")["entities"]
    assert preserve("Anne and Ann", {"Ann": "A"}) == "Anne and A"
    r = {"start": 0, "end": 5000, "en": "go home now", "si": "අපි යමු " * 6}
    parts = optimize([r], Options(width=10, lines=1))
    assert len(parts) > 1 and all(len(units(p["si"])) <= 10 for p in parts)
