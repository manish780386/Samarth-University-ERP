import { useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api";
import { useAuth } from "../auth";
import { visibleNav } from "../resources";
import { ROLE_NAMES } from "../types";

export default function Layout() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  useLocation();
  const unread = useQuery({ queryKey: ["unread"], queryFn: async () => (await api.get("/notifications/unread_count/")).data.count as number, refetchInterval: 60_000 });
  const groups = visibleNav(user!.role);
  return (
    <div className="shell">
      <aside className={`sidebar ${open ? "open" : ""}`} onClick={() => setOpen(false)}>
        <div className="brand">
          <b>Samarth University</b>
          <span>Campus ERP</span>
        </div>
        <nav aria-label="Main">
          {groups.map((g) => (
            <div className="nav-group" key={g.title}>
              <h4>{g.title}</h4>
              {g.items.map((i) => (
                <NavLink key={i.path} to={i.path} end={i.path === "/"} className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>
                  {i.label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
      </aside>
      <div className="main">
        <header className="topbar">
          <button className="btn ghost sm menu-btn" onClick={() => setOpen((o) => !o)} aria-label="Open menu">
            Menu
          </button>
          <div className="grow" />
          <Link to="/notifications" className="bell">
            Notifications{!!unread.data && <i>{unread.data}</i>}
          </Link>
          <Link to="/profile" className="who" style={{ textDecoration: "none", color: "inherit" }}>
            <b>{user!.full_name || user!.username}</b>
            <span>{ROLE_NAMES[user!.role]}</span>
          </Link>
          <button className="btn ghost sm" onClick={logout}>
            Sign out
          </button>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
