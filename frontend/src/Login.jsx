import { useState } from "react";
import { api } from "./api";

export default function Login({ onLogin }) {
  const [usn, setUsn] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await api("/auth/login", { method: "POST", body: JSON.stringify({ usn, password }) });
      onLogin({ token: res.access_token, student: res.student });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="login-page">
      <form className="card login" onSubmit={submit}>
        <h1>Academic Portal</h1>
        <p className="muted">Sign in with your USN</p>

        <label htmlFor="usn">USN / Student ID</label>
        <input id="usn" value={usn} onChange={(e) => setUsn(e.target.value)} autoComplete="username" required />

        <label htmlFor="password">Password</label>
        <input
          id="password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
          required
        />

        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button type="submit" disabled={busy}>
          {busy ? "Signing in…" : "Sign in"}
        </button>
        {import.meta.env.DEV && <p className="muted small">Demo: 1RV22CS001 / Student@123</p>}
      </form>
    </div>
  );
}
