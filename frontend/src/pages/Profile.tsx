import { FormEvent, useState } from "react";
import { api, errText } from "../api";
import { useAuth } from "../auth";
import { ROLE_NAMES } from "../types";
import { useToast } from "../ui";

export default function Profile() {
  const { user, refreshMe } = useAuth();
  const toast = useToast();
  const [form, setForm] = useState({ first_name: user!.first_name ?? "", last_name: user!.last_name ?? "", email: user!.email ?? "", phone: user!.phone ?? "" });
  const [pw, setPw] = useState({ old_password: "", new_password: "" });
  const save = async (e: FormEvent) => {
    e.preventDefault();
    try { await api.patch("/auth/me/", form); await refreshMe(); toast("Profile updated."); } catch (e) { toast(errText(e), "err"); }
  };
  const change = async (e: FormEvent) => {
    e.preventDefault();
    try { await api.post("/auth/change-password/", pw); setPw({ old_password: "", new_password: "" }); toast("Password changed."); } catch (e) { toast(errText(e), "err"); }
  };
  const u: any = user;
  return (
    <section>
      <header className="page-head"><div><h1>My profile</h1><p className="muted">{ROLE_NAMES[user!.role]} · {user!.username}{u.department_label ? ` · ${u.department_label}` : ""}{u.student ? ` · ${u.student.program_label}, semester ${u.student.current_semester}` : ""}</p></div></header>
      <div className="grid2">
        <form className="panel" onSubmit={save}>
          <h3>Contact details</h3>
          {(["first_name", "last_name", "email", "phone"] as const).map((k) => (
            <div className="field" key={k}><label htmlFor={k}>{k.replace("_", " ").replace(/^./, (c) => c.toUpperCase())}</label>
              <input id={k} type={k === "email" ? "email" : "text"} value={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} /></div>
          ))}
          <button className="btn primary">Save changes</button>
        </form>
        <form className="panel" onSubmit={change}>
          <h3>Change password</h3>
          <div className="field"><label htmlFor="op">Current password</label><input id="op" type="password" autoComplete="current-password" value={pw.old_password} onChange={(e) => setPw({ ...pw, old_password: e.target.value })} required /></div>
          <div className="field"><label htmlFor="np">New password</label><input id="np" type="password" autoComplete="new-password" minLength={8} value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} required /><small>At least 8 characters, not too common.</small></div>
          <button className="btn primary">Update password</button>
        </form>
      </div>
    </section>
  );
}
