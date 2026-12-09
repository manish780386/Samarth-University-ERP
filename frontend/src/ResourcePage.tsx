import { FormEvent, ReactNode, useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient, keepPreviousData } from "@tanstack/react-query";
import { api, download, errText } from "./api";
import { useAuth } from "./auth";
import { ActionDef, Field, Resource } from "./schema";
import { Badge, Empty, FieldInput, fmtDate, fmtDateTime, Modal, Spinner, useToast } from "./ui";

const PAGE_SIZE = 20;

function cell(col: Resource["columns"][number], row: any): ReactNode {
  if (col.render) return col.render(row);
  const v = row[col.key];
  if (v === null || v === undefined || v === "") return "—";
  if (col.badge) return <Badge value={String(v)} />;
  if (typeof v === "boolean") return v ? "Yes" : "No";
  if (typeof v === "string" && /^\d{4}-\d{2}-\d{2}T/.test(v)) return fmtDateTime(v);
  if (typeof v === "string" && /^\d{4}-\d{2}-\d{2}$/.test(v)) return fmtDate(v);
  return String(v);
}

function initial(fields: Field[], row?: any) {
  const v: Record<string, any> = {};
  for (const f of fields) {
    let x = row ? row[f.name] : f.defaultValue;
    if (f.type === "datetime" && x) x = String(x).slice(0, 16);
    if (f.type === "file") x = undefined;
    if (f.type === "password") x = "";
    v[f.name] = x ?? (f.type === "checkbox" ? false : "");
  }
  return v;
}

export function buildPayload(fields: Field[], values: Record<string, any>, editing: boolean, force?: boolean) {
  const out: Record<string, any> = {};
  let hasFile = false;
  for (const f of fields) {
    if (editing && f.createOnly) continue;
    let v = values[f.name];
    if (f.type === "file") {
      if (v instanceof File) {
        out[f.name] = v;
        hasFile = true;
      }
      continue;
    }
    if (f.type === "password" && !v) continue;
    if (f.type === "number") v = v === "" ? null : Number(v);
    else if (f.type === "select" || f.type === "date" || f.type === "time") v = v === "" ? null : v;
    else if (f.type === "datetime") v = v ? new Date(v).toISOString() : null;
    out[f.name] = v;
  }
  if (hasFile || force) {
    const fd = new FormData();
    Object.entries(out).forEach(([k, v]) => {
      if (v === null || v === undefined) return;
      fd.append(k, v instanceof File ? v : String(v));
    });
    return fd;
  }
  return out;
}

function FormFields({ fields, values, set }: { fields: Field[]; values: Record<string, any>; set: (n: string, v: any) => void }) {
  return (
    <div className="form-grid">
      {fields.map((f) => (
        <div key={f.name} className={f.type === "textarea" ? "span2" : ""}>
          <FieldInput field={f} value={values[f.name]} onChange={(v) => set(f.name, v)} />
        </div>
      ))}
    </div>
  );
}

function FormModal({ res, row, onClose, onSaved }: { res: Resource; row?: any; onClose: () => void; onSaved: () => void }) {
  const { user } = useAuth();
  const toast = useToast();
  const fixed: Record<string, any> = row ? {} : Object.fromEntries(Object.entries(res.fixedValues?.(user) ?? {}).filter(([, v]) => v !== undefined && v !== null));
  const fields = res.fields.filter((f) => !(row && f.createOnly) && !(f.name in fixed));
  const [values, setValues] = useState(() => initial(res.fields, row));
  const m = useMutation({
    mutationFn: async () => {
      const body = buildPayload(res.fields, { ...values, ...fixed }, !!row, res.multipart);
      return row ? api.patch(`${res.endpoint}${row.id}/`, body) : api.post(res.endpoint, body);
    },
    onSuccess: () => {
      toast(row ? "Changes saved." : "Created.");
      onSaved();
    },
    onError: (e) => toast(errText(e), "err"),
  });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    m.mutate();
  };
  return (
    <Modal title={row ? `Edit ${res.title.toLowerCase()}` : res.addLabel ?? `Add ${res.title.toLowerCase()}`} onClose={onClose} wide>
      <form onSubmit={submit}>
        <FormFields fields={fields} values={values} set={(n, v) => setValues((s) => ({ ...s, [n]: v }))} />
        <div className="modal-foot">
          <button type="button" className="btn ghost" onClick={onClose}>
            Cancel
          </button>
          <button className="btn primary" disabled={m.isPending}>
            {m.isPending ? "Saving…" : "Save"}
          </button>
        </div>
      </form>
    </Modal>
  );
}

function ThreadModal({ row, endpoint, onClose }: { row: any; endpoint: string; onClose: () => void }) {
  const toast = useToast();
  const qc = useQueryClient();
  const [text, setText] = useState("");
  const q = useQuery({ queryKey: ["thread", endpoint, row.id], queryFn: async () => (await api.get(`${endpoint}${row.id}/comment/`)).data });
  const send = useMutation({
    mutationFn: () => api.post(`${endpoint}${row.id}/comment/`, { message: text }),
    onSuccess: () => {
      setText("");
      qc.invalidateQueries({ queryKey: ["thread", endpoint, row.id] });
    },
    onError: (e) => toast(errText(e), "err"),
  });
  return (
    <Modal title={row.subject ?? "Replies"} onClose={onClose}>
      <p className="muted">{row.description}</p>
      <div className="thread">
        {q.isLoading && <Spinner />}
        {q.data?.length === 0 && <Empty text="No replies yet." />}
        {q.data?.map((c: any) => (
          <div key={c.id} className="comment">
            <b>{c.author}</b> <span className="muted">{fmtDateTime(c.created_at)}</span>
            <div>{c.message}</div>
          </div>
        ))}
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (text.trim()) send.mutate();
        }}
        className="inline-form"
      >
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Write a reply" aria-label="Reply" />
        <button className="btn primary" disabled={send.isPending}>
          Send reply
        </button>
      </form>
    </Modal>
  );
}

export function ActionModal({ action, row, onClose, onDone }: { action: ActionDef; row?: any; onClose: () => void; onDone: () => void }) {
  const toast = useToast();
  const fields = action.prompt ?? [];
  const [values, setValues] = useState(() => initial(fields));
  const url = typeof action.endpoint === "function" ? action.endpoint(row) : action.endpoint;
  const m = useMutation({
    mutationFn: async () => {
      const extra = action.body?.(row) ?? {};
      const built = buildPayload(fields, values, false, action.multipart);
      let payload: any;
      if (built instanceof FormData) {
        Object.entries(extra).forEach(([k, v]) => built.append(k, String(v)));
        payload = built;
      } else payload = { ...extra, ...built };
      return action.method === "patch" ? api.patch(url, payload) : api.post(url, payload);
    },
    onSuccess: (r) => {
      const d = r.data ?? {};
      const msg = d.detail ?? (d.created !== undefined ? `Created ${d.created}${d.errors?.length ? `, ${d.errors.length} rows failed` : ""}.` : d.enrolled !== undefined ? `Enrolled ${d.enrolled} students.` : d.receipt_no ? `Done. Receipt ${d.receipt_no}.` : d.enrollment_no ? `Admitted as ${d.enrollment_no}. Login: ${d.username}.` : "Done.");
      toast(msg);
      onDone();
    },
    onError: (e) => toast(errText(e), "err"),
  });
  return (
    <Modal title={action.promptTitle ?? action.label} onClose={onClose}>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          m.mutate();
        }}
      >
        {action.confirm && <p>{action.confirm}</p>}
        {fields.length > 0 && <FormFields fields={fields} values={values} set={(n, v) => setValues((s) => ({ ...s, [n]: v }))} />}
        <div className="modal-foot">
          <button type="button" className="btn ghost" onClick={onClose}>
            Cancel
          </button>
          <button className={`btn ${action.danger ? "danger" : "primary"}`} disabled={m.isPending}>
            {m.isPending ? "Working…" : action.label}
          </button>
        </div>
      </form>
    </Modal>
  );
}

export default function ResourcePage({ res }: { res: Resource }) {
  const { user } = useAuth();
  const role = user!.role;
  const qc = useQueryClient();
  const toast = useToast();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [term, setTerm] = useState("");
  const [filters, setFilters] = useState<Record<string, string>>({});
  const [form, setForm] = useState<{ row?: any } | null>(null);
  const [act, setAct] = useState<{ action: ActionDef; row?: any } | null>(null);
  const [thread, setThread] = useState<any>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      setTerm(search);
      setPage(1);
    }, 350);
    return () => clearTimeout(t);
  }, [search]);

  const canWrite = !!res.writeRoles && (role === "ADMIN" || res.writeRoles.includes(role));
  const canDelete = !!res.deleteRoles && (role === "ADMIN" || res.deleteRoles.includes(role));
  const allowed = (a: ActionDef, row?: any) => (!a.roles || a.roles.includes(role)) && (!a.show || !row || a.show(row));
  const params = { page, page_size: PAGE_SIZE, ...(term ? { search: term } : {}), ...res.params, ...Object.fromEntries(Object.entries(filters).filter(([, v]) => v)) };
  const q = useQuery({ queryKey: ["res", res.endpoint, params], queryFn: async () => (await api.get(res.endpoint, { params })).data, placeholderData: keepPreviousData });
  const reload = () => {
    qc.invalidateQueries({ queryKey: ["res", res.endpoint] });
    qc.invalidateQueries({ queryKey: ["options"] });
  };
  const del = useMutation({
    mutationFn: (row: any) => api.delete(`${res.endpoint}${row.id}/`),
    onSuccess: () => {
      toast("Deleted.");
      reload();
    },
    onError: (e) => toast(errText(e), "err"),
  });

  const run = async (a: ActionDef, row?: any) => {
    if (a.thread) return setThread(row);
    if (a.download) {
      try {
        const url = typeof a.endpoint === "function" ? a.endpoint(row) : a.endpoint;
        await download(url, a.download(row));
      } catch (e: any) {
        // blob error bodies are not JSON-parsed by axios; give a useful message
        toast(e?.response?.status === 404 ? "Nothing to download yet." : "Could not download this file.", "err");
      }
      return;
    }
    setAct({ action: a, row });
  };

  const rows: any[] = q.data?.results ?? [];
  const count: number = q.data?.count ?? 0;
  const pages = Math.max(1, Math.ceil(count / PAGE_SIZE));
  const rowActions = (res.rowActions ?? []).filter((a) => !a.roles || a.roles.includes(role));
  const showActions = canWrite || canDelete || rowActions.length > 0;

  return (
    <section>
      <header className="page-head">
        <div>
          <h1>{res.title}</h1>
          {res.subtitle && <p className="muted">{res.subtitle}</p>}
        </div>
        <div className="head-actions">
          {(res.toolbar ?? []).filter((a) => allowed(a)).map((a) => (
            <button key={a.label} className="btn ghost" onClick={() => run(a)}>
              {a.label}
            </button>
          ))}
          {canWrite && (
            <button className="btn primary" onClick={() => setForm({})}>
              {res.addLabel ?? "Add new"}
            </button>
          )}
        </div>
      </header>

      <div className="filters">
        {res.search !== false && <input className="search" placeholder="Search…" value={search} onChange={(e) => setSearch(e.target.value)} aria-label="Search" />}
        {(res.filters ?? []).map((f) => (
          <div key={f.name} className="filter">
            <FieldInput field={{ ...f, label: f.label, required: false }} value={filters[f.name] ?? ""} onChange={(v) => { setFilters((s) => ({ ...s, [f.name]: v })); setPage(1); }} />
          </div>
        ))}
      </div>

      <div className="table-wrap">
        {q.isLoading ? (
          <Spinner />
        ) : q.isError ? (
          <Empty text={errText(q.error)} />
        ) : rows.length === 0 ? (
          <Empty text={res.empty ?? "Nothing here yet."} />
        ) : (
          <table>
            <thead>
              <tr>
                {res.columns.map((c) => (
                  <th key={c.key}>{c.label}</th>
                ))}
                {showActions && <th className="actions-col">Actions</th>}
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id}>
                  {res.columns.map((c) => (
                    <td key={c.key}>{cell(c, row)}</td>
                  ))}
                  {showActions && (
                    <td className="actions-col">
                      {rowActions.filter((a) => allowed(a, row)).map((a) => (
                        <button key={a.label} className={`link ${a.danger ? "danger" : ""}`} onClick={() => run(a, row)}>
                          {a.label}
                        </button>
                      ))}
                      {canWrite && res.canEdit !== false && (
                        <button className="link" onClick={() => setForm({ row })}>
                          Edit
                        </button>
                      )}
                      {canDelete && (
                        <button className="link danger" onClick={() => window.confirm("Delete this record? It is archived, not erased.") && del.mutate(row)}>
                          Delete
                        </button>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {count > PAGE_SIZE && (
        <div className="pager">
          <button className="btn ghost" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
            Previous
          </button>
          <span>
            Page {page} of {pages} · {count} records
          </span>
          <button className="btn ghost" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>
            Next
          </button>
        </div>
      )}

      {form && <FormModal res={res} row={form.row} onClose={() => setForm(null)} onSaved={() => { setForm(null); reload(); }} />}
      {act && <ActionModal action={act.action} row={act.row} onClose={() => setAct(null)} onDone={() => { setAct(null); reload(); }} />}
      {thread && <ThreadModal row={thread} endpoint={res.endpoint} onClose={() => setThread(null)} />}
    </section>
  );
}
