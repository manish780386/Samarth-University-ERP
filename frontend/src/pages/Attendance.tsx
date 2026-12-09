import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { api, errText, list } from "../api";
import { useAuth } from "../auth";
import { Empty, Spinner, useToast } from "../ui";

const Pct = ({ v, min = 75 }: { v: number; min?: number }) => (
  <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
    <div className={`bar ${v < min ? "low" : ""}`} style={{ width: 110 }}><i style={{ width: `${Math.min(v, 100)}%` }} /></div>
    <b>{v}%</b>
  </div>
);

function StudentView() {
  const q = useQuery({ queryKey: ["att-me"], queryFn: async () => (await api.get("/attendance/my_summary/")).data });
  if (q.isLoading) return <Spinner />;
  if (!q.data?.length) return <Empty text="No attendance recorded yet." />;
  return (
    <div className="table-wrap">
      <table>
        <thead><tr><th>Subject</th><th>Attended</th><th>Held</th><th>Percentage</th><th>Status</th></tr></thead>
        <tbody>{q.data.map((r: any) => (
          <tr key={r.offering}><td>{r.subject_code} {r.subject}</td><td>{r.attended}</td><td>{r.total}</td><td><Pct v={r.percent} /></td><td>{r.shortage ? <span className="badge bad">shortage</span> : <span className="badge ok">ok</span>}</td></tr>
        ))}</tbody>
      </table>
    </div>
  );
}

function Take() {
  const toast = useToast();
  const offs = useQuery({ queryKey: ["offs-mine"], queryFn: async () => (await api.get("/offerings/mine/", { params: { current: 1 } })).data as any[] });
  const [offering, setOffering] = useState("");
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10));
  const [period, setPeriod] = useState("1");
  const [topic, setTopic] = useState("");
  const [rows, setRows] = useState<any[] | null>(null);

  const load = useMutation({
    mutationFn: async () => (await api.get("/attendance/sheet/", { params: { offering, date, period } })).data,
    onSuccess: (d) => { setRows(d.students); setTopic(d.topic ?? ""); },
    onError: (e) => toast(errText(e), "err"),
  });
  const save = useMutation({
    mutationFn: () => api.post("/attendance/mark/", { offering: Number(offering), date, period: Number(period), topic, records: rows!.map((r) => ({ student: r.id, status: r.status })) }),
    onSuccess: (r) => toast(`Saved attendance for ${r.data.records} students.`),
    onError: (e) => toast(errText(e), "err"),
  });
  const notify = useMutation({
    mutationFn: () => api.post("/attendance/notify_shortage/", { offering: Number(offering) }),
    onSuccess: (r) => toast(`Notified ${r.data.notified} students with low attendance.`),
    onError: (e) => toast(errText(e), "err"),
  });
  const set = (id: number, status: string) => setRows((rs) => rs!.map((r) => (r.id === id ? { ...r, status } : r)));
  const count = (s: string) => rows?.filter((r) => r.status === s).length ?? 0;

  return (
    <>
      <div className="row">
        <div className="field"><label htmlFor="o">Course</label>
          <select id="o" value={offering} onChange={(e) => { setOffering(e.target.value); setRows(null); }}>
            <option value="">Select a course…</option>{offs.data?.map((o) => <option key={o.id} value={o.id}>{o.label} · {o.subject_label?.split(" - ")[1]}</option>)}
          </select></div>
        <div className="field"><label htmlFor="d">Date</label><input id="d" type="date" value={date} onChange={(e) => setDate(e.target.value)} /></div>
        <div className="field" style={{ minWidth: 90 }}><label htmlFor="pp">Period</label><input id="pp" type="number" min={1} max={10} value={period} onChange={(e) => setPeriod(e.target.value)} /></div>
        <button className="btn primary" disabled={!offering || load.isPending} onClick={() => load.mutate()}>Load roll call</button>
      </div>
      {rows && (
        <>
          <div className="row">
            <div className="field" style={{ flex: 1 }}><label htmlFor="t">Topic covered</label><input id="t" value={topic} onChange={(e) => setTopic(e.target.value)} /></div>
            <button className="btn ghost" onClick={() => setRows(rows.map((r) => ({ ...r, status: "P" })))}>Mark all present</button>
          </div>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Enrollment no.</th><th>Name</th><th>Status</th></tr></thead>
              <tbody>{rows.map((r) => (
                <tr key={r.id}><td>{r.enrollment_no}</td><td>{r.name}</td>
                  <td><div className="seg" role="group" aria-label={`Status for ${r.name}`}>
                    {[["P", "Present"], ["A", "Absent"], ["OD", "On duty"], ["L", "Leave"]].map(([v, l]) => <button key={v} type="button" className={`${r.status === v ? "on" : ""} ${v}`} onClick={() => set(r.id, v)} aria-pressed={r.status === v}>{l}</button>)}
                  </div></td></tr>
              ))}</tbody>
            </table>
          </div>
          <div className="pager">
            <span>Present {count("P")} · Absent {count("A")} · On duty {count("OD")} · Leave {count("L")}</span>
            <span style={{ display: "flex", gap: 8 }}>
              <button className="btn ghost" onClick={() => notify.mutate()} disabled={notify.isPending}>Alert low-attendance students</button>
              <button className="btn primary" onClick={() => save.mutate()} disabled={save.isPending}>{save.isPending ? "Saving…" : "Save attendance"}</button>
            </span>
          </div>
        </>
      )}
    </>
  );
}

function Shortage() {
  const q = useQuery({ queryKey: ["att-short"], queryFn: async () => (await api.get("/attendance/shortage/")).data as any[] });
  if (q.isLoading) return <Spinner />;
  if (!q.data?.length) return <Empty text="No student is below the minimum attendance." />;
  return (
    <div className="table-wrap">
      <table>
        <thead><tr><th>Enrollment no.</th><th>Name</th><th>Subject</th><th>Attended / held</th><th>Percentage</th></tr></thead>
        <tbody>{q.data.map((r, i) => <tr key={i}><td>{r.enrollment_no}</td><td>{r.name}</td><td>{r.subject_code} {r.subject}</td><td>{r.attended} / {r.total}</td><td><Pct v={r.percent} /></td></tr>)}</tbody>
      </table>
    </div>
  );
}

export default function Attendance() {
  const { user } = useAuth();
  const role = user!.role;
  const canTake = role === "FACULTY" || role === "HOD";
  const [tab, setTab] = useState(canTake ? "take" : "short");
  return (
    <section>
      <header className="page-head"><div><h1>Attendance</h1><p className="muted">Students below 75% in a subject may be barred from exams.</p></div></header>
      {role === "STUDENT" ? <StudentView /> : (
        <>
          <div className="tabs" role="tablist">
            {canTake && <button role="tab" className={tab === "take" ? "on" : ""} onClick={() => setTab("take")}>Take attendance</button>}
            <button role="tab" className={tab === "short" ? "on" : ""} onClick={() => setTab("short")}>Shortage list</button>
          </div>
          {tab === "take" && canTake ? <Take /> : <Shortage />}
        </>
      )}
    </section>
  );
}
