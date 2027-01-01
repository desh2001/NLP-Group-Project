export const root = "/api/v1";
export type Cue = {
  review?: {
    phrases: { english: string; sinhala: string }[];
    entities: string[];
  };
  peaks?: number[];
  start: number;
  end: number;
  en: string;
  si: string;
  source?: number;
  machine?: string;
  warnings?: string[];
};
export type Project = {
  id: string;
  name: string;
  size: number;
  filename: string;
  count: number;
  version: number;
  media: {
    duration: number;
    video: string;
    tracks: { language: string; codec: string }[];
  };
  task?: {
    state: string;
    stage: string;
    error: string;
    progress: number;
    id: string;
  };
  options: Record<string, any>;
};
let refreshing: Promise<Response> | undefined;
export async function api<T = any>(
  path: string,
  body?: unknown,
  method = body ? "POST" : "GET",
  retry = true,
): Promise<T> {
  const form = body instanceof FormData;
  const r = await fetch(root + path, {
    method,
    headers: form ? {} : { "Content-Type": "application/json" },
    body: form ? body : JSON.stringify(body),
  });
  if (r.status === 401 && retry && !path.startsWith("/auth/l")) {
    refreshing ??= fetch(root + "/auth/refresh", { method: "POST" }).finally(
      () => (refreshing = undefined),
    );
    if ((await refreshing).ok) return api(path, body, method, false);
  }
  if (!r.ok)
    throw Error(
      String((await r.json().catch(() => ({}))).detail || r.statusText),
    );
  return r.json();
}
export function upload(
  data: FormData,
  progress: (n: number) => void,
): Promise<Project> {
  return new Promise((resolve, reject) => {
    const x = new XMLHttpRequest();
    x.open("POST", root + "/projects");
    x.upload.onprogress = (e) =>
      progress(Math.round((e.loaded * 100) / e.total));
    x.onerror = () => reject(Error("Upload interrupted"));
    x.onload = () => {
      try {
        const p = JSON.parse(x.responseText);
        if (x.status >= 400) throw Error(p.detail);
        resolve(p);
      } catch (e) {
        reject(e);
      }
    };
    x.send(data);
  });
}
