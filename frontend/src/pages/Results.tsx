import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, download, errText, list } from "../api";
import { useAuth } from "../auth";
import ResourcePage, { ActionModal } from "../ResourcePage";
import { Resource } from "../schema";
import { Badge, Empty, FieldInput, Spinner, useToast } from "../ui";

const semResults: Resource = {
  title: "Semester results", endpoint: "/semester-results/", writeRoles: [], search: false,
  columns: [{ key: "student_label", label: "Student" }, { key: "semester_label", label: "Semester" }, { key: "sgpa", label: "SGPA" }, { key: "cgpa", label: "CGPA" }, { key: "credits_earned", label: "Credits earned" }, { key: "backlogs", label: "Backlogs" }, { key: "is_published", label: "Published" }],
  fields: [],
  filters: [{ name: "semester", label: "Semester", type: "select", options: { endpoint: "/semesters/" } }],
  rowActions: [{ label: "Marksheet PDF", roles: ["ADMIN", "HOD", "EXAM_CELL"], endpoint: (r) => `/semester-results/${r.id}/marksheet/`, download: (r) => `marksheet_${r.id}.pdf` }],
};

function ExamControl() {
  const toast = useToast();
  const qc = useQueryClient();
  const [sem, setSem] = useState("");
  const call = useMutation({
    mutationFn: ({ path, body }: { path: string; body: any }) => api.post(path, body),
    onSuccess: (r) => { toast(r.data.students_processed !== undefined ? `Computed results for ${r.data.students_processed} students.` : r.data.published ? `Published for ${r.data.students} students.` : "Unpublished."); qc.invalidateQueries({ queryKey: ["res"] }); },
    onError: (e) => toast(errText(e), "err"),
  });
  return (
    <div className="panel">
      <h3>Result processing</h3>
      <p className="muted" style={{ marginBottom: 12 }}>1) Faculty enter marks → 2) Compute (grades, SGPA, CGPA, backlogs) → 3) Review below → 4) Publish. Students are notified on publish.</p>
      <div className="row">
        <FieldInput field={{ name: "sem", label: "Semester", type: "select", options: { endpoint: "/semesters/" } }} value={sem} onChange={setSem} />
        <button className="btn ghost" disabled={!sem || call.isPending} onClick={() => call.mutate({ path: "/subject-results/compute/", body: { semester: Number(sem) } })}>Compute results</button>
        <button className="btn primary" disabled={!sem || call.isPending} onClick={() => window.confirm("Publish results to students now?") && call.mutate({ path: "/subject-results/publish/", body: { semester: Number(sem), publish: true } })}>Publish</button>
        <button className="btn ghost" disabled={!sem || call.isPending} onClick={() => call.mutate({ path: "/subject-results/publish/", body: { semester: Number(sem), publish: false } })}>Unpublish</button>
      </div>
    </div>
  );
}

function StudentResults() {
  const [reval, setReval] = useState<any>(null);
  const sems = useQuery({ queryKey: ["my-sem-results"], queryFn: () => list("/semester-results/") });
  const subs = useQuery({ queryKey: ["my-sub-results"], queryFn: () => list("/subject-results/") });
  if (sems.isLoading || subs.isLoading) return <Spinner />;
  if (!sems.data?.length) return <Empty text="No results have been published yet." />;
  const latest = sems.data[sems.data.length - 1];
  return (
    <section>
      <header className="page-head"><div><h1>My results</h1><p className="muted">Cumulative CGPA: <b>{latest.cgpa}</b></p></div>
        <button className="btn ghost" onClick={() => download("/semester-results/transcript/", "transcript.pdf").catch(() => {})}>Download full transcript</button></header>
      {sems.data.map((s: any) => (
        <div className="panel sem-card" key={s.id}>
          <div className="sem-head"><h3>{s.semester_label}</h3>
            <span>SGPA <b>{s.sgpa}</b> · Credits {s.credits_earned}/{s.credits_total} · {s.backlogs ? <Badge value="REJECTED" /> : <Badge value="PAID" />} {s.backlogs ? `${s.backlogs} backlog(s)` : "All cleared"}
              <button className="link" onClick={() => download(`/semester-results/${s.id}/marksheet/`, `marksheet_sem${s.id}.pdf`).catch(() => {})}>Marksheet PDF</button></span></div>
          <div className="table-wrap"><table>
            <thead><tr><th>Subject</th><th>Credits</th><th>Internal</th><th>External</th><th>Total</th><th>Grade</th><th /></tr></thead>
            <tbody>{(subs.data ?? []).filter((r: any) => r.semester === s.semester).map((r: any) => (
              <tr key={r.id}><td>{r.subject_label}</td><td>{r.credits}</td><td>{r.internal_marks}</td><td>{r.external_marks}</td><td>{r.total_marks}/{r.max_total}</td>
                <td><b>{r.grade}</b> {!r.passed && <Badge value="REJECTED" />}</td><td><button className="link" onClick={() => setReval(r)}>Request revaluation</button></td></tr>
            ))}</tbody></table></div>
        </div>
      ))}
      {reval && <ActionModal row={reval} onClose={() => setReval(null)} onDone={() => setReval(null)}
        action={{ label: "Submit request", promptTitle: `Revaluation: ${reval.subject_label}`, endpoint: "/revaluations/", body: (r) => ({ subject_result: r.id }), prompt: [{ name: "reason", label: "Why do you want revaluation?", type: "textarea" }], confirm: "Revaluation may increase or decrease your marks." }} />}
    </section>
  );
}

export default function Results() {
  const { user } = useAuth();
  if (user!.role === "STUDENT") return <StudentResults />;
  return (
    <section>
      {user!.role === "EXAM_CELL" && <ExamControl />}
      <ResourcePage res={semResults} />
    </section>
  );
}
