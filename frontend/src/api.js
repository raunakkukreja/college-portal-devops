import { useEffect, useState } from "react";

// Empty/unset VITE_API_URL -> same-origin /api (Vite proxy in dev, nginx in Docker).
const BASE_URL = import.meta.env.VITE_API_URL || "/api";

export async function api(path, { token, ...options } = {}) {
  const res = await fetch(BASE_URL + path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token && { Authorization: `Bearer ${token}` }),
    },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const error = new Error(typeof data.detail === "string" ? data.detail : `Request failed (${res.status})`);
    error.status = res.status;
    throw error;
  }
  return data;
}

/** GET `path` with the bearer token; returns { loading } | { data } | { error }. */
export function useApi(path, token) {
  const [state, setState] = useState({});
  useEffect(() => {
    let live = true;
    api(path, { token }).then(
      (data) => live && setState({ path, data }),
      (error) => live && setState({ path, error }),
    );
    return () => {
      live = false;
    };
  }, [path, token]);
  return state.path === path ? state : { loading: true };
}
