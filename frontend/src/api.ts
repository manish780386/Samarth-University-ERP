import axios from "axios";

export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL ?? "/api" });

api.interceptors.request.use((cfg) => {
  const t = localStorage.getItem("access");
  if (t) cfg.headers.Authorization = `Bearer ${t}`;
  return cfg;
});

let refreshing: Promise<string | null> | null = null;
api.interceptors.response.use(
  (r) => r,
  async (err) => {
    const orig = err.config;
    const canRefresh = err.response?.status === 401 && !orig?._retry && localStorage.getItem("refresh") && !String(orig?.url).includes("auth/");
    if (!canRefresh) return Promise.reject(err);
    orig._retry = true;
    refreshing ??= axios
      .post(`${api.defaults.baseURL}/auth/refresh/`, { refresh: localStorage.getItem("refresh") })
      .then((r) => {
        localStorage.setItem("access", r.data.access);
        if (r.data.refresh) localStorage.setItem("refresh", r.data.refresh);
        return r.data.access as string;
      })
      .catch(() => {
        localStorage.clear();
        window.location.href = "/login";
        return null;
      })
      .finally(() => {
        refreshing = null;
      });
    const token = await refreshing;
    if (!token) return Promise.reject(err);
    orig.headers.Authorization = `Bearer ${token}`;
    return api(orig);
  }
);

/** Turns any DRF error payload into one readable sentence. */
export function errText(e: any): string {
  const d = e?.response?.data;
  if (!d) return e?.message ?? "Something went wrong.";
  if (typeof d === "string") return d.slice(0, 200);
  if (d.detail) return String(d.detail);
  const parts: string[] = [];
  const walk = (k: string, v: any) => {
    if (Array.isArray(v)) parts.push(`${k && k !== "non_field_errors" ? k.replace(/_/g, " ") + ": " : ""}${v.map(String).join(" ")}`);
    else if (v && typeof v === "object") Object.entries(v).forEach(([kk, vv]) => walk(kk, vv));
    else parts.push(`${k}: ${v}`);
  };
  Object.entries(d).forEach(([k, v]) => walk(k, v));
  return parts.join(" | ") || "Request failed.";
}

export async function list(endpoint: string, params: Record<string, any> = {}): Promise<any[]> {
  const r = await api.get(endpoint, { params: { page_size: 500, ...params } });
  return Array.isArray(r.data) ? r.data : r.data.results;
}

export async function download(url: string, filename: string) {
  const r = await api.get(url, { responseType: "blob" });
  const href = URL.createObjectURL(r.data);
  const a = document.createElement("a");
  a.href = href;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(href);
}

export const money = (v: any) => "₹" + Number(v ?? 0).toLocaleString("en-IN", { maximumFractionDigits: 2 });
