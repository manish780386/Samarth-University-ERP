import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, list } from "../api";
import { useAuth } from "../auth";
import { Empty, Spinner } from "../ui";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const hhmm = (t: string) => t.slice(0, 5);

function Grid({ rows }: { rows: any[] }) {
  if (!rows.length) return <Empty text="No classes scheduled." />;
  const slots = Array.from(new Set(rows.map((r) => hhmm(r.start_time) + "-" + hhmm(r.end_time)))).sort();
  return (
    <div className="table-wrap">
      <table className="tt">
        <thead><tr><th style={{ width: 110 }}>Time</th>{DAYS.map((d) => <th key={d}>{d}</th>)}</tr></thead>
        <tbody>{slots.map((s) => (
          <tr key={s}><th scope="row">{s}</th>
            {DAYS.map((_, di) => <td key={di}>{rows.filter((r) => r.day === di && hhmm(r.start_time) + "-" + hhmm(r.end_time) === s).map((r) => (
              <div className="slot" key={r.id}><b>{r.subject}</b><span>{[r.section, r.room, r.faculty].filter(Boolean).join(" · ")}</span></div>
            ))}</td>)}
          </tr>
        ))}</tbody>
      </table>
    </div>
  );
}

export default function Timetable() {
  const { user } = useAuth();
  const personal = user!.role === "STUDENT" || user!.role === "FACULTY";
  const [section, setSection] = useState("");
  const sections = useQuery({ queryKey: ["sections-all"], queryFn: () => list("/sections/"), enabled: !personal });
  const mine = useQuery({ queryKey: ["tt-mine"], queryFn: async () => (await api.get("/timetable/mine/")).data as any[], enabled: personal });
  const bySection = useQuery({
    queryKey: ["tt-section", section],
    queryFn: async () => (await list("/timetable/", { offering__section: section })).map((e: any) => ({ ...e, subject: e.offering_label, room: e.room_label ?? "" })),
    enabled: !personal && !!section,
  });
  const rows = personal ? mine.data : bySection.data;
  return (
    <section>
      <header className="page-head"><div><h1>Timetable</h1><p className="muted">{personal ? "Your weekly schedule for the current semester." : "Pick a section to see its weekly schedule."}</p></div></header>
      {!personal && (
        <div className="row"><div className="field"><label htmlFor="s">Section</label>
          <select id="s" value={section} onChange={(e) => setSection(e.target.value)}><option value="">Select…</option>{sections.data?.map((s: any) => <option key={s.id} value={s.id}>{s.label}</option>)}</select></div></div>
      )}
      {(personal ? mine.isLoading : bySection.isLoading) ? <Spinner /> : rows ? <Grid rows={rows} /> : !personal && <Empty text="Choose a section." />}
    </section>
  );
}
