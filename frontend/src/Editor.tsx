import { useEffect, useRef, useState } from "react";
import { Project, Cue, api, root } from "./api";
import { Undo2, Redo2, Download, Save } from "lucide-react";
export default function Editor({ project: p }: { project: Project }) {
  const path = "/projects/" + p.id;
  const video = useRef<HTMLVideoElement>(null),
    [time, seek] = useState(0),
    [size, font] = useState(23),
    [both, bilingual] = useState(false);
  const [rows, show] = useState<Cue[]>([]),
    [past, history] = useState<Cue[][]>([]),
    [future, next] = useState<Cue[][]>([]);
  const [dirty, mark] = useState(false),
    [busy, wait] = useState(false),
    [message, set] = useState("Loading…"),
    version = useRef(0);
  const [fmt, format] = useState("srt"),
    [lang, language] = useState("si"),
    [search, find] = useState(""),
    [delay, offset] = useState(0);
  useEffect(() => {
    api(path + "/subtitles")
      .then((r) => {
        version.current = r.version;
        show(r.rows);
        set("Saved");
      })
      .catch((e) => set(String(e)));
  }, [path]);
  function change(r: Cue[]) {
    history([...past.slice(-29), rows]);
    next([]);
    show(r);
    mark(true);
    set("Unsaved");
  }
  async function save() {
    if (!dirty || busy) return;
    wait(true);
    try {
      const r = await api(
        path + "/subtitles",
        {
          rows: rows.map(({ en, si, start, end, source }) => ({
            en,
            si,
            start,
            end,
            source,
          })),
          version: version.current,
        },
        "PUT",
      );
      version.current = r.version;
      show(r.rows);
      mark(false);
      set("Saved");
    } catch (e) {
      set(String(e));
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    if (!dirty) return;
    const timer = setTimeout(save, 2500);
    function warn(e: BeforeUnloadEvent) {
      e.preventDefault();
      e.returnValue = true;
    }
    function key(e: KeyboardEvent) {
      if (e.ctrlKey && e.key === "s") {
        e.preventDefault();
        save();
      }
    }
    window.addEventListener("beforeunload", warn);
    function leave(e: MouseEvent) {
      if (
        (e.target as Element).closest("aside a") &&
        !confirm("Discard unsaved changes?")
      ) {
        e.preventDefault();
        e.stopPropagation();
      }
    }
    document.addEventListener("click", leave, true);
    window.addEventListener("keydown", key);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("beforeunload", warn);
      document.removeEventListener("click", leave, true);
      window.removeEventListener("keydown", key);
    };
  }, [rows, dirty]);
  const current = rows.findIndex((r) => r.start <= time && time < r.end),
    cue = rows[current];
  const duration = Math.max(p.media.duration * 1000, rows.at(-1)?.end || 1);
  function jump(n: number) {
    seek(n);
    if (video.current) video.current.currentTime = n / 1000;
  }
  useEffect(() => {
    if (video.current && !video.current.paused)
      document
        .getElementById("cue" + current)
        ?.scrollIntoView({ block: "nearest" });
  }, [current]);
  return (
    <section>
      <div className="actions">
        <button
          disabled={busy || !past.length}
          aria-label="Undo"
          onClick={() => {
            next([rows, ...future]);
            show(past.at(-1)!);
            history(past.slice(0, -1));
            mark(true);
            set("Unsaved");
          }}
        >
          <Undo2 />
        </button>
        <button
          aria-label="Redo"
          disabled={busy || !future.length}
          onClick={() => {
            history([...past, rows]);
            show(future[0]);
            next(future.slice(1));
            mark(true);
            set("Unsaved");
          }}
        >
          <Redo2 />
        </button>
        <button onClick={save} disabled={busy || !dirty}>
          <Save />
          Save
        </button>
        <small role="status">{busy ? "Saving…" : message}</small>
        <select
          aria-label="Language"
          onChange={(e) => language(e.target.value)}
        >
          <option value="si">Sinhala</option>
          <option value="en">English</option>
          <option value="both">Bilingual</option>
        </select>
        <select aria-label="Format" onChange={(e) => format(e.target.value)}>
          {["srt", "vtt", "json", "csv", "txt"].map((f) => (
            <option key={f}>{f}</option>
          ))}
        </select>
        <a
          className="primary"
          href={
            dirty ||
            (lang !== "en" &&
              !["csv", "json"].includes(fmt) &&
              rows.some((r) => !r.si.trim()))
              ? undefined
              : root + path + "/export?fmt=" + fmt + "&lang=" + lang
          }
          download
        >
          <Download />
          Export
        </a>
      </div>
      <div className="editor">
        <div>
          <div className="preview">
            {p.media.tracks.length > 0 && (
              <video
                controls
                ref={video}
                src={root + path + "/media"}
                onTimeUpdate={(e) => seek(e.currentTarget.currentTime * 1000)}
                onError={() =>
                  set(
                    "Browser cannot decode this media. Convert to MP4 for playback.",
                  )
                }
              />
            )}
            <strong style={{ fontSize: size }}>
              {both && cue?.en}
              <br />
              {cue?.si}
            </strong>
          </div>
          {rows[0]?.peaks && (
            <svg
              aria-label="Audio waveform"
              viewBox="0 0 320 42"
              onClick={(e) =>
                jump(
                  (duration * e.nativeEvent.offsetX) /
                    e.currentTarget.clientWidth,
                )
              }
            >
              {rows[0].peaks.map((v, i) => (
                <line
                  key={i}
                  x1={i}
                  x2={i}
                  y1={21 - 20 * v}
                  y2={21 + 20 * v}
                  stroke={
                    (i * duration) / 320 < time
                      ? "var(--accent)"
                      : "var(--muted)"
                  }
                />
              ))}
            </svg>
          )}
          <div className="timeline">
            {rows.map((r, i) => (
              <button
                aria-label={"Seek " + (i + 1)}
                key={i}
                style={{
                  left: (100 * r.start) / duration + "%",
                  width: (100 * (r.end - r.start)) / duration + "%",
                }}
                onClick={() => jump(r.start)}
              />
            ))}
          </div>
          <input
            type="range"
            aria-label="Playback position"
            value={time}
            max={duration}
            onChange={(e) => jump(+e.target.value)}
          />
          <code>{(time / 1000).toFixed(3)} s</code>
          <div className="actions">
            <label>
              <input
                type="checkbox"
                onChange={(e) => bilingual(e.target.checked)}
              />{" "}
              Bilingual
            </label>
            <label>
              Size
              <input
                type="number"
                min={10}
                max={50}
                value={size}
                onChange={(e) => font(+e.target.value)}
              />
            </label>
            <label>
              Delay (ms)
              <input
                type="number"
                value={delay}
                onChange={(e) => offset(+e.target.value)}
              />
            </label>
            <button
              disabled={busy}
              onClick={() =>
                change(
                  rows.map((r) => ({
                    ...r,
                    start: r.start + delay,
                    end: r.end + delay,
                  })),
                )
              }
            >
              Apply
            </button>
          </div>
        </div>
        <fieldset disabled={busy}>
          <div className="actions">
            <input
              placeholder="Find text"
              value={search}
              onChange={(e) => find(e.target.value)}
            />
            <button
              disabled={!search}
              onClick={() => {
                const s = prompt("Replace Sinhala matches with");
                if (s !== null)
                  change(
                    rows.map((r) => ({ ...r, si: r.si.replaceAll(search, s) })),
                  );
              }}
            >
              Replace
            </button>
            <button
              onClick={() => {
                const start = (rows.at(-1)?.end || 0) + 100;
                change([...rows, { start, end: start + 1500, en: "", si: "" }]);
              }}
            >
              Add cue
            </button>
          </div>
          <div className="scroll">
            {rows.map((r, i) => {
              if (
                !(r.en + " " + r.si)
                  .toLowerCase()
                  .includes(search.toLowerCase())
              )
                return null;
              const b = rows[i + 1];
              const patch = (v: Partial<Cue>) =>
                change(rows.map((c, j) => (i === j ? { ...c, ...v } : c)));
              return (
                <div
                  id={"cue" + i}
                  className={"panel " + (current === i ? "selected" : "")}
                  key={i}
                >
                  <div className="actions">
                    <button onClick={() => jump(r.start)}>#{i + 1}</button>
                    {(["start", "end"] as const).map((k) => (
                      <label key={k}>
                        {k} ms
                        <input
                          type="number"
                          value={r[k]}
                          onChange={(e) => patch({ [k]: +e.target.value })}
                        />
                      </label>
                    ))}
                    <small>{r.review?.entities.join(" · ")}</small>
                    <small>{r.warnings?.join(" · ")}</small>
                  </div>
                  {r.review?.phrases.map((x) => (
                    <p key={x.english}>
                      Draft glossary · {x.english} → {x.sinhala}
                    </p>
                  ))}
                  {(["en", "si"] as const).map((k) => (
                    <textarea
                      aria-label={k + " " + (i + 1)}
                      key={k}
                      lang={k}
                      value={r[k]}
                      onChange={(e) => patch({ [k]: e.target.value })}
                    />
                  ))}
                  <div className="actions">
                    <button
                      disabled={!b}
                      onClick={() =>
                        change([
                          ...rows.slice(0, i),
                          {
                            ...r,
                            en: r.en + " " + b.en,
                            si: r.si + " " + b.si,
                            end: b.end,
                          },
                          ...rows.slice(i + 2),
                        ])
                      }
                    >
                      Merge
                    </button>
                    <button
                      disabled={!r.si.trim().includes(" ")}
                      onClick={() => {
                        const mid = Math.floor((r.start + r.end) / 2),
                          half = (s: string, n: number) => {
                            const a = s.trim().split(" "),
                              k = Math.ceil(a.length / 2);
                            return (n ? a.slice(k) : a.slice(0, k)).join(" ");
                          };
                        change([
                          ...rows.slice(0, i),
                          {
                            ...r,
                            end: mid,
                            en: half(r.en, 0),
                            si: half(r.si, 0),
                          },
                          {
                            ...r,
                            start: mid,
                            en: half(r.en, 1),
                            si: half(r.si, 1),
                          },
                          ...rows.slice(i + 1),
                        ]);
                      }}
                    >
                      Split
                    </button>
                    <button
                      disabled={rows.length === 1}
                      onClick={() => change(rows.filter((_, j) => i !== j))}
                    >
                      Delete
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </fieldset>
      </div>
    </section>
  );
}
