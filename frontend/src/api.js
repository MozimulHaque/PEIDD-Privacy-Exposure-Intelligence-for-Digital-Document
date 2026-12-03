// Token is kept in memory only (not localStorage) to limit XSS exposure; refresh the page => log in again.
let token = null;
export const setToken = (t) => { token = t; };
export async function api(path, { method = "GET", body, form } = {}) {
  const headers = token ? { Authorization: `Bearer ${token}` } : {};
  if (body) headers["Content-Type"] = "application/json";
  let res;
  try {
    res = await fetch(path, { method, headers, body: form ?? (body ? JSON.stringify(body) : undefined) });
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error("Cannot reach the PRIVEX API. Check the server connection and try again.");
    }
    throw error;
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Request failed");
  return data;
}
