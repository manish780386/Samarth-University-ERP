import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { api, errText, list } from "../api";
import { useAuth } from "../auth";
import { Empty, Spinner, useToast } from "../ui";

export default function MarksEntry() {
  const { user } = useAuth();
  const toast = useToast();
  const [schedule, setSchedule] = useState("");
  const [rows, setRows] = useState<any[] | null>(null);
  const [meta, setMeta] = useState<{ max: number; locked: boolean } | null>(null);

  const schedules = useQuery({
    queryKey: ["marks-schedules"],
    queryFn: () => list("/exam-schedules/", user!.role === "FACULTY" ? { offering__faculty: user!.id } : {}),
  });
  const load = useMutation({
    mutationFn: async (id: string) => (await api.get(`/exam-schedules/${id}/sheet/`)).data,
    onSuccess: (d) => { setRows(d.students); setMeta({ max: Number(d.max_marks), locked: d.locked }); },
    onError: (e) => toast(errText(e), "err"),
  });
  const save = useMutation({
    mutationFn: () => api.post(`/exam-schedules/${schedule}/enter_marks/`, { marks: rows!.filter((r) => r.is_absent || r.marks_obtained !== "").map((r) => ({ student: r.id, marks_obtained: r.marks_obtained === "" ? 0 : r.marks_obtained, is_absent: r.is_absent })) }),
    onSuccess: (r) => toast(`Saved marks for ${r.data.saved} students.`),
    onError: (e) => toast(errText(e), "err"),
  });
  const edit = (id: number, patch: any) => setRows((rs) => rs!.map((r) => (r.id === id ? { ...r, ...patch } : r)));
  const filled = rows?.filter((r) => r.is_absent || r.marks_obtained !== "").length ?? 0;
  const over = (r: any) => r.marks_obtained !== "" && (Number(r.marks_obtained) > (meta?.max ?? 0) || Number(r.marks_obtained) < 0);

  return (
    <section>
      <header className="page-head"><div><h1>Marks entry</h1><p className="muted">Choose an exam paper, type marks, save. The exam cell locks marks after moderation.</p></div></header>
      <div className="row">
        <div className="field" style={{ minWidth: 360 }}><label htmlFor="sch">Exam paper</label>
          <select id="sch" value={schedule} onChange={(e) => { setSchedule(e.target.value); setRows(null); if (e.target.value) load.mutate(e.target.value); }}>
            <option value="">Select…</option>
            {schedules.data?.map((s: any) => <option key={s.id} value={s.id}>{s.exam_label} · {s.offering_label}</option>)}
          </select></div>
      </div>
      {load.isPending && <Spinner />}
      {schedules.data?.length === 0 && <Empty text="No exam papers are assigned to you." />}
      {rows && meta && (
        <>
          {meta.locked && <div className="alert">These marks are locked{user!.role === "EXAM_CELL" ? " (you can still edit as exam cell)" : ". Ask the exam cell to unlock them"}.</div>}
          <div className="table-wrap">
            <table>
              <thead><tr><th>Enrollment no.</th><th>Name</th><th>Marks (out of {meta.max})</th><th>Absent</th></tr></thead>
              <tbody>{rows.map((r) => (
                <tr key={r.id}><td>{r.enrollment_no}</td><td>{r.name}</td>
                  <td><input type="number" step="0.5" min={0} max={meta.max} style={{ width: 110, borderColor: over(r) ? "var(--bad)" : undefined }} aria-label={`Marks for ${r.name}`} value={r.marks_obtained} disabled={r.is_absent || (meta.locked && user!.role !== "EXAM_CELL")} onChange={(e) => edit(r.id, { marks_obtained: e.target.value })} /></td>
                  <td><input type="checkbox" aria-label={`Absent: ${r.name}`} checked={r.is_absent} disabled={meta.locked && user!.role !== "EXAM_CELL"} onChange={(e) => edit(r.id, { is_absent: e.target.checked })} /></td></tr>
              ))}</tbody>
            </table>
          </div>
          <div className="pager"><span>{filled} of {rows.length} entered</span>
            <button className="btn primary" disabled={save.isPending || rows.some(over) || (meta.locked && user!.role !== "EXAM_CELL")} onClick={() => save.mutate()}>{save.isPending ? "Saving…" : "Save marks"}</button></div>
        </>
      )}
    </section>
  );
}
