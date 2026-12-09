import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import Layout from "./components/Layout";
import ResourcePage from "./ResourcePage";
import { RESOURCES, visibleNav } from "./resources";
import { Spinner } from "./ui";
import Login, { ForgotPassword, ResetPassword } from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Attendance from "./pages/Attendance";
import Timetable from "./pages/Timetable";
import MarksEntry from "./pages/MarksEntry";
import Results from "./pages/Results";
import Profile from "./pages/Profile";
import Notifications from "./pages/Notifications";

export default function App() {
  const { user, loading } = useAuth();
  if (loading) return <Spinner />;
  if (!user)
    return (
      <Routes>
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />
        <Route path="*" element={<Login />} />
      </Routes>
    );
  const allowed = new Set(visibleNav(user.role).flatMap((g) => g.items.map((i) => i.path)));
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="/attendance" element={<Attendance />} />
        <Route path="/timetable" element={<Timetable />} />
        <Route path="/marks-entry" element={<MarksEntry />} />
        <Route path="/results" element={<Results />} />
        <Route path="/profile" element={<Profile />} />
        <Route path="/notifications" element={<Notifications />} />
        {Object.entries(RESOURCES).map(([key, res]) =>
          allowed.has(`/${key}`) ? <Route key={key} path={`/${key}`} element={<ResourcePage key={key} res={res} />} /> : null
        )}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
      <Route path="/login" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
