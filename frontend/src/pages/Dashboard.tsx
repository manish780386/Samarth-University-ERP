import { ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Link } from "react-router-dom";
import { api, list, money } from "../api";
import { useAuth } from "../auth";
import { Empty, fmtDateTime, Spinner } from "../ui";

const Ledger = ({ items }: { items: [string, ReactNode, boolean?][] }) => (
  <div className="ledger">
    {items.map(([label, value, warn]) => (
      <div key={label} className={warn ? "warn" : ""}>
        <b>{value}</b>
        <span>{label}</span>
      </div>
    ))}
  </div>
);

const Chart = ({ title, data, x, y, fmt }: { title: string; data: any[]; x: string; y: string; fmt?: (v: number) => string }) => (
  <div className="panel">
    <h3>{title}</h3>
    {data?.length ? (
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e3e9ec" vertical={false} />
          <XAxis dataKey={x} tick={{ fontSize: 12 }} />
          <YAxis tick={{ fontSize: 12 }} tickFormatter={fmt} width={fmt ? 56 : 36} />
          <Tooltip formatter={(v: any) => (fmt ? fmt(Number(v)) : v)} />
          <Bar dataKey={y} fill="#2c6074" radius={[3, 3, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    ) : (
      <Empty text="No data yet." />
    )}
  </div>
);

function Today({ rows }: { rows: any[] }) {
  return (
    <div className="panel">
      <h3>Today's classes</h3>
      {rows?.length ? <ul className="list">{rows.map((r, i) => <li key={i}><span><b>{r.time}</b> &nbsp;{r.subject}</span><span className="muted">{r.section ?? ""} {r.room}</span></li>)}</ul> : <Empty text="No classes today." />}
    </div>
  );
}

function Institution({ d, title }: { d: any; title: string }) {
  const money0 = (v: number) => "₹" + (v >= 100000 ? (v / 100000).toFixed(1) + "L" : v.toLocaleString("en-IN"));
  return (
    <>
      <Ledger items={[["Students", d.counts.students], ["Faculty", d.counts.faculty], ["Average attendance", d.attendance_percent != null ? d.attendance_percent + "%" : "—"], ["Fees collected", money(d.fees.collected)], ["Fees pending", money(d.fees.pending), d.fees.pending > 0], ["Open grievances", d.counts.open_grievances], ["Pending leaves", d.counts.pending_leaves]]} />
      <div className="grid2">
        <Chart title="Students by programme" data={d.students_by_program} x="program__name" y="count" />
        <Chart title="Fee collection, last 6 months" data={d.fee_collection_monthly} x="month" y="total" fmt={money0} />
        <Chart title="Attendance by department (%)" data={d.attendance_by_department} x="department" y="percent" />
        <div className="panel">
          <h3>Library and placement</h3>
          <ul className="list">
            <li><span>Books on loan</span><b>{d.library.issued}</b></li>
            <li><span>Overdue books</span><b>{d.library.overdue}</b></li>
            <li><span>Open placement drives</span><b>{d.placement.openings}</b></li>
            <li><span>Applications received</span><b>{d.placement.applications}</b></li>
            <li><span>Students selected</span><b>{d.placement.selected}</b></li>
          </ul>
        </div>
      </div>
    </>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const q = useQuery({ queryKey: ["dashboard"], queryFn: async () => (await api.get("/dashboard/")).data });
  const notices = useQuery({ queryKey: ["dash-notices"], queryFn: () => list("/notices/", { page_size: 5 }) });
  if (q.isLoading) return <Spinner />;
  const d = q.data ?? {};
  return (
    <section>
      <header className="page-head">
        <div>
          <h1>Hello, {user!.first_name || user!.username}</h1>
          <p className="muted">{new Date().toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long", year: "numeric" })}</p>
        </div>
      </header>

      {d.institution && d.institution.counts && <Institution d={d.institution} title="Institution" />}
      {d.institution && !d.institution.counts && (
        <>
          <Ledger items={[["Billed", money(d.institution.fees.billed)], ["Collected", money(d.institution.fees.collected)], ["Pending", money(d.institution.fees.pending), true]]} />
          <Chart title="Fee collection, last 6 months" data={d.institution.fee_collection_monthly} x="month" y="total" />
        </>
      )}

      {d.student && (
        <>
          {d.student.attendance_shortage.length > 0 && <div className="alert">Attendance is below {d.min_attendance}% in: <b>{d.student.attendance_shortage.join(", ")}</b>. <Link to="/attendance">See details</Link></div>}
          <Ledger items={[["CGPA", d.student.cgpa || "—"], ["Last SGPA", d.student.last_sgpa ?? "—"], ["Attendance", d.student.attendance_overall != null ? d.student.attendance_overall + "%" : "—", (d.student.attendance_overall ?? 100) < d.min_attendance], ["Fees due", money(d.student.fees_due), d.student.fees_due > 0], ["Semester", d.student.semester]]} />
          <div className="grid2">
            <Today rows={d.student.today} />
            <div className="panel">
              <h3>Assignments due</h3>
              {d.student.assignments_due.length ? <ul className="list">{d.student.assignments_due.map((a: any) => <li key={a.id}><span>{a.title}</span><span className="muted">{fmtDateTime(a.due_at)}</span></li>)}</ul> : <Empty text="Nothing pending. Nice." />}
            </div>
          </div>
        </>
      )}

      {d.faculty && (
        <>
          <Ledger items={[["Courses this semester", d.faculty.courses], ["Submissions to grade", d.faculty.to_grade], ["Low-attendance records", d.faculty.low_attendance, d.faculty.low_attendance > 0], ["Student leaves pending", d.faculty.pending_leaves]]} />
          <Today rows={d.faculty.today} />
        </>
      )}

      {d.exam && <Ledger items={[["Results awaiting publish", d.exam.results_unpublished, d.exam.results_unpublished > 0], ["Results published", d.exam.results_published]]} />}
      {d.library && <Ledger items={[["Books on loan", d.library.issued], ["Overdue", d.library.overdue, d.library.overdue > 0]]} />}
      {d.placement && <Ledger items={[["Open drives", d.placement.openings], ["Applications", d.placement.applications], ["Selected", d.placement.selected]]} />}
      {d.hostel && <Ledger items={[["Rooms", d.hostel.rooms], ["Residents", d.hostel.residents]]} />}

      <div className="panel">
        <h3>Latest notices</h3>
        {notices.data?.length ? <ul className="list">{notices.data.map((n: any) => <li key={n.id}><span><b>{n.title}</b><br /><span className="muted">{n.body.slice(0, 140)}</span></span><span className="muted">{fmtDateTime(n.created_at)}</span></li>)}</ul> : <Empty text="No notices." />}
      </div>
    </section>
  );
}
