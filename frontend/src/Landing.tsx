import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Play,
  Pause,
  AudioLines,
  Languages,
  SlidersHorizontal,
  Download,
  PenLine,
  Subtitles,
} from "lucide-react";
export const Brand = () => (
  <Link className="brand" to="/">
    <Subtitles size={34} />
    SubLanka <span>AI</span>
  </Link>
);
export default function Landing() {
  const [t, set] = useState(1.4),
    [play, toggle] = useState(false),
    [lines, edit] = useState(["අපි ගෙදර යමු.", "අන්තිම දුම්රිය එනවා."]);
  useEffect(() => {
    if (play) {
      const timer = setInterval(() => set((x) => (x + 0.1) % 8), 100);
      return () => clearInterval(timer);
    }
  }, [play]);
  const i = t < 4 ? 0 : 1;
  return (
    <main className="landing">
      <header>
        <Brand />
        <nav>
          <a href="#features">Features</a>
          <a href="#how">How It Works</a>
          <a href="#research">Research</a>
        </nav>
        <Link to="/login">Login</Link>
        <Link className="primary" to="/register">
          Get Started <ArrowRight size={16} />
        </Link>
      </header>
      <section className="hero">
        <div>
          <small className="tag">
            <AudioLines size={17} /> ENGLISH TO SINHALA
          </small>
          <h1>
            Turn Every <br />
            Dialogue Into <em>Sinhala.</em>
          </h1>
          <p>
            Generate synchronized Sinhala subtitles from English videos using
            speech recognition and neural machine translation.
          </p>
          <div className="actions">
            <Link className="primary" to="/register">
              Generate Subtitles <ArrowRight size={18} />
            </Link>
            <a className="button" href="#how">
              <Play size={15} />
              Explore How It Works
            </a>
          </div>
        </div>
        <div className="demo panel">
          <div className="between">
            <b>Subtitle preview</b>
            <small>Interactive demo · Silent</small>
          </div>
          <div className="scene">
            <svg
              viewBox="0 0 640 330"
              role="img"
              aria-label="Original illustration of the last train crossing a mountain valley at dusk"
            >
              <defs>
                <linearGradient id="sky" x2="0" y2="1">
                  <stop stopColor="#34456d" />
                  <stop offset=".54" stopColor="#ed9380" />
                  <stop offset=".75" stopColor="#ffd18b" />
                </linearGradient>
              </defs>
              <rect width="640" height="330" fill="url(#sky)" />
              <circle cx="445" cy="146" r="52" fill="#ffe6ac" />
              {[0, 1, 2, 3].map((j) => (
                <path
                  key={j}
                  fill={["#966375", "#604969", "#293959", "#122b42"][j]}
                  d={
                    "M0 330 " +
                    Array.from(
                      { length: 81 },
                      (_, k) =>
                        "L" +
                        k * 8 +
                        " " +
                        (140 +
                          j * 35 +
                          32 * Math.sin(k / 11 + j * 3) +
                          10 * Math.cos(k / 4 + j) +
                          4 * Math.cos(k * 8)),
                    ).join(" ") +
                    " V330Z"
                  }
                />
              ))}
              <path d="M0 204H640V216H0Z" fill="#0c1a30" />
              {Array.from({ length: 10 }, (_, k) => (
                <path
                  key={k}
                  d={
                    "M" +
                    k * 70 +
                    " 330v-120h70v120h-9v-78a26 26 0 0 0-52 0v78Z"
                  }
                  fill="#0c1a30"
                />
              ))}
              <g transform={"translate(" + (t * 56 - 100) + " 181)"}>
                {[0, 1, 2, 3].map((x) => (
                  <g key={x} transform={"translate(" + x * 82 + " 0)"}>
                    <rect width="81" height="23" rx="5" fill="#192238" />
                    {Array.from({ length: 7 }, (_, k) => (
                      <rect
                        key={k}
                        x={6 + k * 10}
                        y="6"
                        width="6"
                        height="8"
                        fill="#ffcf87"
                      />
                    ))}
                  </g>
                ))}
              </g>
              {Array.from({ length: 42 }, (_, k) => (
                <path
                  key={k}
                  transform={
                    "translate(" +
                    k * 16 +
                    " 330) scale(" +
                    (0.25 +
                      Math.pow(Math.abs(k - 21) / 21, 3) * 1.9 +
                      Math.sin(k) * 0.16) +
                    ")"
                  }
                  d="M-20 0L-8 -24H-16L-6 -48H-11L0 -86L11 -48H6L16 -24H8L20 0Z"
                  fill="#081522"
                />
              ))}
            </svg>
            <strong>{lines[i]}</strong>
          </div>
          <div className="actions">
            <button
              aria-label={play ? "Pause" : "Play"}
              onClick={() => toggle(!play)}
            >
              {play ? <Pause /> : <Play />}
            </button>
            <code>00:0{t.toFixed(1)}</code>
            <div
              className="wave"
              onClick={(e) =>
                set((8 * e.nativeEvent.offsetX) / e.currentTarget.clientWidth)
              }
            >
              {Array.from({ length: 95 }, (_, k) => (
                <i
                  key={k}
                  style={{
                    height:
                      5 + Math.abs(25 * Math.cos(k * 0.21) * Math.sin(k * 7)),
                    background: k < 12 * t ? "var(--accent)" : "#52647d",
                  }}
                />
              ))}
            </div>
            <code>00:08</code>
          </div>
          <div className="line">
            <small>EN</small>
            {i ? "The last train is coming." : "Let’s go home."}
          </div>
          <label className="line">
            <small>SI</small>
            <input
              aria-label="Edit demo translation"
              value={lines[i]}
              onChange={(e) =>
                edit(lines.map((l, n) => (n === i ? e.target.value : l)))
              }
            />
            <PenLine size={16} />
          </label>
        </div>
      </section>
      <section id="how">
        <small>HOW IT WORKS</small>
        <h2>From speech to subtitles</h2>
        <div className="grid" id="features">
          {[AudioLines, Languages, SlidersHorizontal, Download].map(
            (Icon, i) => (
              <article key={i}>
                <Icon />
                <h3>
                  {["Transcribe", "Translate", "Fine-tune timing", "Export"][i]}
                </h3>
                <p>
                  {
                    [
                      "Select the English audio track or start with a subtitle file.",
                      "Run NLLB locally to generate Sinhala dialogue.",
                      "Review both languages and adjust cues against playback.",
                      "Save UTF-8 SRT, WebVTT or a transcript.",
                    ][i]
                  }
                </p>
              </article>
            ),
          )}
        </div>
      </section>
      <section id="research">
        <h2>Research</h2>
        <p>
          Compare baseline translation with sentence and context adapters on
          held-out films. NLLB is for non-commercial research.
        </p>
      </section>
    </main>
  );
}
