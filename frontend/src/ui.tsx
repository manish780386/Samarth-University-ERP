import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { list } from "./api";
import { Field } from "./schema";

/* ---------- toasts ---------- */
type Toast = { id: number; text: string; kind: "ok" | "err" };
const ToastCtx = createContext<(text: string, kind?: "ok" | "err") => void>(() => {});
export const useToast = () => useContext(ToastCtx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Toast[]>([]);
  const push = useCallback((text: string, kind: "ok" | "err" = "ok") => {
    const id = Date.now() + Math.random();
    setItems((s) => [...s, { id, text, kind }]);
    setTimeout(() => setItems((s) => s.filter((t) => t.id !== id)), kind === "err" ? 7000 : 3500);
  }, []);
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {items.map((t) => (
          <div key={t.id} className={`toast ${t.kind}`}>
            {t.text}
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}

/* ---------- small pieces ---------- */
export function Modal({ title, onClose, children, wide }: { title: string; onClose: () => void; children: ReactNode; wide?: boolean }) {
  useEffect(() => {
    const h = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", h);
    return () => window.removeEventListener("keydown", h);
  }, [onClose]);
  return (
    <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className={`modal ${wide ? "wide" : ""}`} role="dialog" aria-modal="true" aria-label={title}>
        <div className="modal-head">
          <h2>{title}</h2>
          <button className="icon-btn" onClick={onClose} aria-label="Close">
            ×
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export const Spinner = () => <div className="spinner" aria-label="Loading" />;
export const Empty = ({ text }: { text: string }) => <div className="empty">{text}</div>;

const TONES: Record<string, string> = {
  PAID: "ok", APPROVED: "ok", ISSUED: "ok", ACTIVE: "ok", RESOLVED: "ok", COMPLETED: "ok", SELECTED: "ok", ADMITTED: "ok", RETURNED: "ok", P: "ok",
  PENDING: "warn", PARTIAL: "warn", REQUESTED: "warn", APPLIED: "warn", OPEN: "warn", IN_PROGRESS: "warn", IN_REVIEW: "warn", SHORTLISTED: "warn", INTERVIEW: "warn",
  REJECTED: "bad", CANCELLED: "bad", SUSPENDED: "bad", DROPPED: "bad", HIGH: "bad", LOST: "bad", A: "bad", WAIVED: "mute", CLOSED: "mute", ALUMNI: "mute",
};
export function Badge({ value }: { value: string }) {
  return <span className={`badge ${TONES[value] ?? "mute"}`}>{String(value).replace(/_/g, " ").toLowerCase()}</span>;
}

/* ---------- form inputs driven by Field ---------- */
export function useOptions(options?: Field["options"]) {
  const q = useQuery({
    queryKey: ["options", options?.endpoint, JSON.stringify(options?.params ?? {})],
    queryFn: () => list(options!.endpoint, options!.params),
    enabled: !!options,
    staleTime: 60_000,
  });
  return { items: (q.data ?? []).map((o: any) => ({ value: String(o.id), label: o.label ?? o.name ?? String(o.id) })), loading: q.isLoading };
}

export function FieldInput({ field, value, onChange }: { field: Field; value: any; onChange: (v: any) => void }) {
  const { items, loading } = useOptions(field.type === "select" ? field.options : undefined);
  const id = `f-${field.name}`;
  const common = { id, name: field.name, required: field.required };
  let input: ReactNode;
  switch (field.type) {
    case "textarea":
      input = <textarea {...common} rows={3} value={value ?? ""} onChange={(e) => onChange(e.target.value)} />;
      break;
    case "checkbox":
      input = (
        <label className="check">
          <input id={id} type="checkbox" checked={!!value} onChange={(e) => onChange(e.target.checked)} /> {field.label}
        </label>
      );
      break;
    case "select":
      input = (
        <select {...common} value={value ?? ""} onChange={(e) => onChange(e.target.value)}>
          <option value="">{loading ? "Loading…" : "Select…"}</option>
          {(field.choices ? field.choices.map(([v, l]) => ({ value: v, label: l })) : items).map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
      );
      break;
    case "file":
      input = <input id={id} name={field.name} type="file" required={field.required} onChange={(e) => onChange(e.target.files?.[0] ?? null)} />;
      break;
    case "datetime":
      input = <input {...common} type="datetime-local" value={value ?? ""} onChange={(e) => onChange(e.target.value)} />;
      break;
    default:
      input = <input {...common} type={field.type ?? "text"} step={field.type === "number" ? "any" : undefined} value={value ?? ""} onChange={(e) => onChange(e.target.value)} />;
  }
  if (field.type === "checkbox") return <div className="field">{input}</div>;
  return (
    <div className="field">
      <label htmlFor={id}>
        {field.label}
        {field.required && <span className="req"> *</span>}
      </label>
      {input}
      {field.help && <small>{field.help}</small>}
    </div>
  );
}

export const fmtDate = (s?: string | null) => (s ? new Date(s).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" }) : "—");
export const fmtDateTime = (s?: string | null) => (s ? new Date(s).toLocaleString("en-IN", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }) : "—");
