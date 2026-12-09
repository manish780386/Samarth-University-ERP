import { FormEvent, useState } from "react";
import { Link, useSearchParams, useNavigate } from "react-router-dom";
import { api, errText } from "../api";
import { useAuth } from "../auth";

const DEMO = [["Admin", "admin", "Admin@12345"], ["HOD", "hod.cse", "Demo@12345"], ["Faculty", "fac01", "Demo@12345"], ["Student", "25cse001", "Demo@12345"], ["Accounts", "accounts", "Demo@12345"], ["Exam cell", "examcell", "Demo@12345"], ["Librarian", "librarian", "Demo@12345"], ["Warden", "warden", "Demo@12345"], ["Placement", "placement", "Demo@12345"]];

export default function Login() {
  const { login } = useAuth();
  const [u, setU] = useState("");
  const [p, setP] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErr("");
    try {
      await login(u.trim(), p);
    } catch (e: any) {
      setErr(e?.response?.status === 401 ? "Wrong username or password." : errText(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="login">
      <div className="login-art">
        <div>
          <b style={{ fontFamily: "var(--serif)", fontSize: 22, color: "#fff" }}>Samarth University</b>
        </div>
        <div>
          <h1>One place for the whole campus.</h1>
          <p>Admissions, classes, attendance, exams, fees, library, hostel and placements, connected and role-aware.</p>
        </div>
        <small style={{ color: "#7fa0ad" }}>Academic session 2026-27</small>
      </div>
      <div className="login-form">
        <form onSubmit={submit}>
          <h2 style={{ marginBottom: 18 }}>Sign in</h2>
          {err && <div className="alert" role="alert">{err}</div>}
          <div className="field"><label htmlFor="u">Username or enrollment number</label><input id="u" value={u} onChange={(e) => setU(e.target.value)} autoComplete="username" autoFocus required /></div>
          <div className="field"><label htmlFor="p">Password</label><input id="p" type="password" value={p} onChange={(e) => setP(e.target.value)} autoComplete="current-password" required /></div>
          <button className="btn primary" style={{ width: "100%" }} disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
          <p style={{ marginTop: 12 }}><Link to="/forgot-password">Forgot password?</Link></p>
          <div className="demo">
            Demo accounts (click to fill):<br />
            {DEMO.map(([label, user, pass]) => (
              <button key={user} type="button" className="btn ghost sm" onClick={() => { setU(user); setP(pass); }}>{label}</button>
            ))}
          </div>
        </form>
      </div>
    </div>
  );
}

export function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [msg, setMsg] = useState("");
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    try { setMsg((await api.post("/auth/forgot-password/", { email })).data.detail); } catch (e) { setMsg(errText(e)); }
  };
  return (
    <div className="login-form" style={{ minHeight: "100%" }}>
      <form onSubmit={submit}>
        <h2 style={{ marginBottom: 18 }}>Reset your password</h2>
        {msg && <div className="alert">{msg}</div>}
        <div className="field"><label htmlFor="e">Registered email</label><input id="e" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></div>
        <button className="btn primary">Send reset link</button>
        <p><Link to="/">Back to sign in</Link></p>
      </form>
    </div>
  );
}

export function ResetPassword() {
  const [q] = useSearchParams();
  const nav = useNavigate();
  const [pw, setPw] = useState("");
  const [msg, setMsg] = useState("");
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    try { await api.post("/auth/reset-password/", { uid: q.get("uid"), token: q.get("token"), password: pw }); nav("/"); } catch (e) { setMsg(errText(e)); }
  };
  return (
    <div className="login-form" style={{ minHeight: "100%" }}>
      <form onSubmit={submit}>
        <h2 style={{ marginBottom: 18 }}>Choose a new password</h2>
        {msg && <div className="alert">{msg}</div>}
        <div className="field"><label htmlFor="pw">New password</label><input id="pw" type="password" value={pw} onChange={(e) => setPw(e.target.value)} minLength={8} required /></div>
        <button className="btn primary">Update password</button>
      </form>
    </div>
  );
}
