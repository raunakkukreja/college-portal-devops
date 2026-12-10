import { useCallback, useEffect, useState } from "react";
import { useApi } from "./api";
import Login from "./Login";
import { Attendance, Marks, Notices, Timetable } from "./views";

const TABS = [
  { id: "marks", label: "Marks", path: "/marks", View: Marks },
  { id: "attendance", label: "Attendance", path: "/attendance", View: Attendance },
  { id: "notices", label: "Notices", path: "/notices", View: Notices },
  { id: "timetable", label: "Timetable", path: "/timetable", View: Timetable },
];
const SESSION_KEY = "portal.session";

function loadSession() {
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY));
  } catch {
    return null;
  }
}

export default function App() {
  const [session, setSession] = useState(loadSession);
  const login = useCallback((s) => {
    localStorage.setItem(SESSION_KEY, JSON.stringify(s));
    setSession(s);
  }, []);
  const logout = useCallback(() => {
    localStorage.removeItem(SESSION_KEY);
    setSession(null);
  }, []);

  return session ? <Dashboard session={session} onLogout={logout} /> : <Login onLogin={login} />;
}

function Dashboard({ session, onLogout }) {
  const [tabId, setTabId] = useState("marks");
  const tab = TABS.find((t) => t.id === tabId);
  const { data, error, loading } = useApi(tab.path, session.token);

  // Expired or invalid token: back to the login screen.
  useEffect(() => {
    if (error?.status === 401) onLogout();
  }, [error, onLogout]);

  return (
    <div className="app">
      <header className="topbar">
        <div>
          <h1>Academic Portal</h1>
          <p className="muted">
            {session.student.name} · {session.student.usn}
          </p>
        </div>
        <button className="ghost" onClick={onLogout}>
          Log out
        </button>
      </header>

      <nav className="tabs" role="tablist">
        {TABS.map((t) => (
          <button
            key={t.id}
            role="tab"
            aria-selected={t.id === tabId}
            className={t.id === tabId ? "tab active" : "tab"}
            onClick={() => setTabId(t.id)}
          >
            {t.label}
          </button>
        ))}
      </nav>

      <main>
        {loading && <p className="muted">Loading…</p>}
        {error && (
          <p className="error" role="alert">
            {error.message}
          </p>
        )}
        {data && <tab.View data={data} />}
      </main>
    </div>
  );
}
