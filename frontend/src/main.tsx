import { createRoot } from "react-dom/client";
import { useState, useEffect } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Link,
  useNavigate,
  useParams,
  Navigate,
} from "react-router-dom";
import {
  QueryClientProvider,
  QueryClient,
  useQuery,
} from "@tanstack/react-query";
import {
  LayoutDashboard,
  Plus,
  Folder,
  Database,
  FlaskConical,
  Cpu,
  Settings,
  BookOpen,
  LogOut,
  Menu,
  UploadCloud,
} from "lucide-react";
import Landing, { Brand } from "./Landing";
import Editor from "./Editor";
import { api, upload, root, Project } from "./api";
import "@fontsource-variable/inter";
import "@fontsource-variable/noto-sans-sinhala";
import "./style.css";
const client = new QueryClient({
  defaultOptions: { queries: { retry: false, staleTime: 1000 } },
});
const links = [
  ["dashboard", "Dashboard", LayoutDashboard],
  ["new", "New Project", Plus],
  ["history", "My Projects", Folder],
  ["models", "AI Models", Cpu],
  ["datasets", "Datasets", Database],
  ["research", "Research Lab", FlaskConical],
  ["settings", "Settings", Settings],
  ["help", "Help", BookOpen],
] as const;
const active = (p: Project) =>
  ["RUNNING", "QUEUED"].includes(p.task?.state || "");
function Auth({ register = false }) {
  const go = useNavigate(),
    [error, set] = useState("");
  return (
    <div className="auth">
      <Brand />
      <form
        className="panel"
        onSubmit={async (e) => {
          e.preventDefault();
          try {
            await api(
              "/auth/" + (register ? "register" : "login"),
              Object.fromEntries(new FormData(e.currentTarget)),
            );
            client.clear();
            go("/studio/dashboard");
          } catch (e) {
            set(String(e));
          }
        }}
      >
        <h2>{register ? "Create your account" : "Welcome back"}</h2>
        <label>
          Email
          <input required type="email" name="email" />
        </label>
        <label>
          Password
          <input
            required
            type="password"
            minLength={10}
            placeholder="10 characters minimum"
            name="password"
          />
        </label>
        <button className="primary">{register ? "Register" : "Login"}</button>
        <p role="alert">{error}</p>
        <Link to={register ? "/login" : "/register"}>
          {register ? "Already registered? Login" : "Create account"}
        </Link>
      </form>
    </div>
  );
}
function Dashboard({ history }: { history: boolean }) {
  const { data, error } = useQuery({
    queryKey: ["projects"],
    queryFn: () => api<Project[]>("/projects"),
    refetchInterval: 4000,
  });
  const [search, set] = useState(""),
    [filter, status] = useState(""),
    [sort, order] = useState(false);
  if (!data) return <p>{error?.message || "Loading projects…"}</p>;
  const done = data.filter((p) => p.task?.state === "COMPLETED");
  const list = data.filter(
    (p) =>
      p.name.toLowerCase().includes(search.toLowerCase()) &&
      (!filter || filter === p.task?.state),
  );
  if (sort) list.sort((a, b) => a.name.localeCompare(b.name));
  return (
    <>
      <div className="between">
        <h2>{history ? "My Projects" : "Dashboard"}</h2>
        <Link className="primary" to="/studio/new">
          <Plus />
          New Project
        </Link>
      </div>
      {!history && (
        <>
          <div className="grid">
            {Object.entries({
              Projects: data.length,
              Completed: done.length,
              Processing: data.filter(active).length,
              Failed: data.filter((p) => p.task?.state === "FAILED").length,
            }).map(([k, v]) => (
              <div className="panel" key={k}>
                <small>{k}</small>
                <h2>{v}</h2>
              </div>
            ))}
          </div>
          <p>
            {Math.round(done.reduce((s, p) => s + p.media.duration, 0))}s
            processed · {data.reduce((s, p) => s + p.count, 0)} cues ·{" "}
            {(data.reduce((s, p) => s + p.size, 0) / 1048576).toFixed(1)} MB
            uploaded
          </p>
        </>
      )}
      <div className="actions">
        <input
          placeholder="Search projects"
          onChange={(e) => set(e.target.value)}
        />
        <select aria-label="Filter" onChange={(e) => status(e.target.value)}>
          <option value="">All states</option>
          {["QUEUED", "RUNNING", "COMPLETED", "CANCELLED", "FAILED"].map(
            (s) => (
              <option key={s}>{s}</option>
            ),
          )}
        </select>
        <button onClick={() => order(!sort)}>{sort ? "A–Z" : "Newest"}</button>
      </div>
      {list.map((p) => (
        <Link
          className="panel between"
          key={p.id}
          to={"/studio/project/" + p.id}
        >
          <b>{p.name}</b>
          <small>
            {p.count} cues · {p.task?.state || "Uploaded"}{" "}
            {active(p) && p.task?.progress + "%"}
          </small>
        </Link>
      ))}
      {!list.length && (
        <p>
          {data.length
            ? "No matches"
            : "Create your first project to start translating."}
        </p>
      )}
    </>
  );
}
function NewProject() {
  const [file, pick] = useState<File>(),
    [n, set] = useState<number>(),
    [error, fail] = useState(""),
    go = useNavigate();
  return (
    <form
      className="panel"
      onSubmit={async (e) => {
        e.preventDefault();
        if (!file) return;
        const d = new FormData(e.currentTarget);
        d.set("file", file);
        set(0);
        try {
          const p = await upload(d, set);
          go("/studio/project/" + p.id);
        } catch (e) {
          fail(String(e));
          set(undefined);
        }
      }}
    >
      <h2>New Project</h2>
      <label>
        Project name
        <input required maxLength={120} name="name" />
      </label>
      <label
        className="drop"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          pick(e.dataTransfer.files[0]);
        }}
      >
        <UploadCloud size={36} />
        {file
          ? file.name + " · " + (file.size / 1048576).toFixed(2) + " MB"
          : "Drop English video, audio, SRT or VTT here, or browse"}
        <input type="file" onChange={(e) => pick(e.target.files?.[0])} />
      </label>
      <p>Only use media you have permission to process.</p>
      <button className="primary" disabled={!file || n !== undefined}>
        {n === undefined
          ? "Upload & inspect"
          : n === 100
            ? "Inspecting…"
            : n + "%"}
      </button>
      <p role="alert">{error}</p>
    </form>
  );
}
type Model = { name: string; size: number };
function useModels() {
  return useQuery({
    queryKey: ["models"],
    queryFn: () => api<Model[]>("/models"),
  });
}
function Work() {
  const { id } = useParams(),
    path = "/projects/" + id;
  const {
    data: p,
    refetch,
    error,
  } = useQuery({
    queryKey: [id],
    queryFn: () => api<Project>(path),
    refetchInterval: (q) =>
      q.state.data && active(q.state.data) ? 1500 : false,
  });
  const models = useModels(),
    go = useNavigate(),
    [msg, set] = useState("");
  if (!p) return <p>{error?.message || "Loading…"}</p>;
  const t = p.task;
  async function act(url: string, body = {}, method = "POST") {
    try {
      set("");
      await api(url, body, method);
      if (method === "DELETE") go("/studio/history");
      else await refetch();
    } catch (e) {
      set(String(e));
    }
  }
  return (
    <>
      <div className="between">
        <h2>{p.name}</h2>
        {!active(p) && (
          <button
            onClick={() =>
              confirm("Delete project and all revisions?") &&
              act(path, {}, "DELETE")
            }
          >
            Delete project
          </button>
        )}
      </div>
      <p>
        {p.filename} · {(p.size / 1048576).toFixed(2)} MB ·{" "}
        {p.media.duration.toFixed(2)} s · {p.media.video}
      </p>
      {active(p) && t ? (
        <div className="panel">
          <h3>
            {t.stage} · {t.progress}%
          </h3>
          <progress value={t.progress} max={100} />
          <button onClick={() => act("/jobs/" + t.id + "/cancel")}>
            Cancel
          </button>
        </div>
      ) : (
        <>
          {t && t.state !== "COMPLETED" && (
            <p role="alert">
              {t.state} {t.error}{" "}
              <button onClick={() => act("/jobs/" + t.id + "/retry")}>
                Retry
              </button>
            </p>
          )}
          {p.version > 0 && <Editor key={p.id} project={p} />}
          <details open={!p.version}>
            <summary>English → Sinhala · Processing settings</summary>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (
                  p.version &&
                  !confirm("Generate a new revision from the original file?")
                )
                  return;
                const d = new FormData(e.currentTarget);
                act(path + "/process", {
                  transcript_only:
                    (e.nativeEvent as SubmitEvent).submitter?.id === "manual",
                  ...Object.fromEntries(d),
                  vad: d.has("vad"),
                  words: d.has("words"),
                });
              }}
            >
              <div className="grid">
                {!!p.media.tracks.length && (
                  <>
                    <label>
                      Audio track
                      <select name="track">
                        {p.media.tracks.map((a, i) => (
                          <option key={i} value={i}>
                            {i + 1} · {a.language} · {a.codec}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Whisper
                      <select
                        name="whisper"
                        defaultValue={
                          models.data?.find((m) => m.size && m.name.length > 1)
                            ?.name || "small.en"
                        }
                      >
                        {models.data
                          ?.filter((m) => m.name.length > 1)
                          .map((m) => (
                            <option
                              key={m.name}
                              disabled={!m.size}
                              value={m.name}
                            >
                              {m.name}
                              {!m.size ? " · missing" : ""}
                            </option>
                          ))}
                      </select>
                    </label>
                    <label>
                      <input type="checkbox" name="vad" defaultChecked /> Detect
                      speech
                    </label>
                    <label>
                      <input type="checkbox" name="words" defaultChecked /> Word
                      timestamps
                    </label>
                  </>
                )}
                <label>
                  Translation
                  <select name="model">
                    {["A", "B", "C"].map((x, i) => (
                      <option
                        key={x}
                        disabled={
                          i > 0 &&
                          !models.data?.some((m) => m.name === x && m.size)
                        }
                        value={x}
                      >
                        {["NLLB-200", "Sentence LoRA", "Context LoRA"][i]}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Device
                  <select name="device">
                    <option>cpu</option>
                    <option>auto</option>
                    <option>cuda</option>
                  </select>
                </label>
                {Object.entries({
                  batch: 2,
                  beams: 4,
                  width: 40,
                  lines: 2,
                  gap: 100,
                  minimum: 1000,
                  maximum: 7000,
                  speed: 17,
                  delay: 0,
                }).map(([k, v]) => (
                  <label key={k}>
                    {k}{" "}
                    {["minimum", "maximum", "gap", "delay"].includes(k)
                      ? "(ms)"
                      : ""}
                    <input
                      type="number"
                      required
                      name={k}
                      defaultValue={p.options[k] ?? v}
                    />
                  </label>
                ))}
              </div>
              <p>
                {models.error?.message ||
                  (!models.data?.some((m) => m.name === "A" && m.size)
                    ? "Check model installation before processing."
                    : "NLLB · non-commercial research only")}
              </p>
              <div className="actions">
                <button className="primary">Generate Subtitles</button>
                <button id="manual">
                  {p.media.tracks.length
                    ? "Transcribe English only"
                    : "Edit manually"}
                </button>
              </div>
            </form>
          </details>
        </>
      )}
      <p role="alert">{msg}</p>
    </>
  );
}
function Tools({ page }: { page: string }) {
  const models = useModels(),
    [msg, set] = useState("");
  const ds = useQuery({
    queryKey: ["datasets"],
    queryFn: () => api("/datasets"),
    enabled: page === "datasets",
  });
  if (page === "models")
    return (
      <>
        <h2>AI Models</h2>
        <p>
          Local weight files · A = NLLB, B = sentence adapter, C = context
          adapter. File presence does not guarantee compatibility.
        </p>
        {models.error?.message}
        {models.data?.map((m) => (
          <div className="panel between" key={m.name}>
            {m.name}
            <small>
              {m.size ? (m.size / 1048576).toFixed(1) + " MB" : "Not installed"}
            </small>
          </div>
        ))}
        <code>python -m app.cli install --whisper small.en</code>
      </>
    );
  if (page === "datasets")
    return (
      <>
        <h2>Datasets</h2>
        <p>
          Import licensed, reviewed English–Sinhala CSV pairs grouped by movie.
        </p>
        <input
          type="file"
          onChange={async (e) => {
            const f = e.target.files?.[0];
            if (!f) return;
            const d = new FormData();
            d.append("file", f);
            try {
              await api("/datasets/import", d);
              set("");
              ds.refetch();
            } catch (e) {
              set(String(e));
            }
          }}
        />
        <p>{msg || ds.error?.message}</p>
        {ds.data?.map((x: any) => (
          <a
            className="panel between"
            key={x.id}
            href={root + "/datasets/" + x.id}
            download={x.name + ".json"}
          >
            {x.name} · {JSON.stringify(x.stats)} <span>Export JSON</span>
          </a>
        ))}
      </>
    );
  if (page === "research") return <Lab />;
  if (page === "settings")
    return (
      <>
        <h2>Settings</h2>
        <button
          onClick={() => {
            localStorage.theme = document.body.classList.toggle("light")
              ? "light"
              : "dark";
          }}
        >
          Toggle light / dark mode
        </button>
      </>
    );
  return (
    <>
      <h2>Help</h2>
      <p>
        Install weights in the backend directory from AI Models. Upload an
        English file in New Project, select a track and generate subtitles.
        Click a cue number to seek. Save before exporting.
      </p>
      <p>
        Times are milliseconds. Resolve overlaps before saving. Use Ctrl+S to
        save. For training and licensing, see docs in the repository.
      </p>
    </>
  );
}
function Lab() {
  const [reports, set] = useState<any[]>([]),
    [err, fail] = useState("");
  return (
    <>
      <h2>Research Lab</h2>
      <p>
        Compare measured report.json files from the evaluation CLI. Select
        reports from the same test split.
      </p>
      <input
        type="file"
        multiple
        accept=".json"
        onChange={async (e) => {
          try {
            const rs = await Promise.all(
              Array.from(e.target.files || [], async (f) =>
                JSON.parse(await f.text()),
              ),
            );
            if (
              rs.some(
                (r) =>
                  r.test !== rs[0].test ||
                  !Number.isFinite(r.bleu) ||
                  !Number.isFinite(r.chrf),
              )
            )
              throw Error("Invalid reports or mismatched test sets");
            set(rs);
            fail("");
          } catch (e) {
            fail(String(e));
          }
        }}
      />
      <p>{err}</p>
      {reports.map((r, i) => (
        <article className="panel" key={i}>
          <h3>{String(r.model)}</h3>
          {["bleu", "chrf"].map((k) => (
            <p key={k}>
              {k} · {r[k].toFixed(2)}
              <progress max={100} value={r[k]} />
            </p>
          ))}
        </article>
      ))}
    </>
  );
}
function Studio() {
  const { page = "project" } = useParams(),
    [closed, toggle] = useState(false),
    go = useNavigate();
  const me = useQuery({ queryKey: ["me"], queryFn: () => api("/auth/me") });
  if (me.error) return <Navigate to="/login" />;
  if (!me.data) return <p>Loading…</p>;
  return (
    <div className={"studio " + (closed ? "closed" : "")}>
      <aside>
        <button aria-label="Toggle navigation" onClick={() => toggle(!closed)}>
          <Menu />
        </button>
        <Brand />
        {links.map(([id, title, Icon]) => (
          <NavLink title={title} key={id} to={"/studio/" + id}>
            <Icon />
            <span>{title}</span>
          </NavLink>
        ))}
        <button
          title="Logout"
          onClick={async () => {
            await api("/auth/logout", {});
            client.clear();
            go("/");
          }}
        >
          <LogOut />
          <span>Logout</span>
        </button>
      </aside>
      <main>
        {page === "project" ? (
          <Work />
        ) : page === "dashboard" || page === "history" ? (
          <Dashboard history={page === "history"} />
        ) : page === "new" ? (
          <NewProject />
        ) : (
          <Tools page={page} />
        )}
      </main>
    </div>
  );
}
function App() {
  useEffect(() => {
    document.body.classList.toggle("light", localStorage.theme === "light");
  }, []);
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Auth />} />
        <Route path="/register" element={<Auth register />} />
        <Route path="/studio/:page" element={<Studio />} />
        <Route path="/studio/project/:id" element={<Studio />} />
      </Routes>
    </BrowserRouter>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <App />
  </QueryClientProvider>,
);
