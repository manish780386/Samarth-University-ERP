import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api, list } from "../api";
import { Empty, fmtDateTime, Spinner } from "../ui";

export default function Notifications() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["notifs"], queryFn: () => list("/notifications/", { page_size: 100 }) });
  const refresh = () => { qc.invalidateQueries({ queryKey: ["notifs"] }); qc.invalidateQueries({ queryKey: ["unread"] }); };
  const readAll = useMutation({ mutationFn: () => api.post("/notifications/mark_all_read/"), onSuccess: refresh });
  const readOne = useMutation({ mutationFn: (id: number) => api.post(`/notifications/${id}/mark_read/`), onSuccess: refresh });
  return (
    <section>
      <header className="page-head"><div><h1>Notifications</h1></div><button className="btn ghost" onClick={() => readAll.mutate()}>Mark all as read</button></header>
      {q.isLoading ? <Spinner /> : !q.data?.length ? <Empty text="You're all caught up." /> : (
        <div className="panel"><ul className="list">{q.data.map((n: any) => (
          <li key={n.id} style={{ opacity: n.is_read ? 0.6 : 1 }}>
            <span><b>{n.title}</b><br /><span className="muted">{n.message}</span>{n.link && <> <Link to={n.link} onClick={() => !n.is_read && readOne.mutate(n.id)}>Open</Link></>}</span>
            <span className="muted" style={{ whiteSpace: "nowrap" }}>{fmtDateTime(n.created_at)} {!n.is_read && <button className="link" onClick={() => readOne.mutate(n.id)}>Mark read</button>}</span>
          </li>))}</ul></div>
      )}
    </section>
  );
}
