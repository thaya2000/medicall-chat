const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";
const KEY = "medicall-staff-key";

export const auth = {
  get: () => sessionStorage.getItem(KEY),
  set: (value) => sessionStorage.setItem(KEY, value),
  clear: () => {
    sessionStorage.removeItem(KEY);
    window.dispatchEvent(new Event("staff-signed-out"));
  },
};

async function request(path, { method = "GET", body, staff = true } = {}) {
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  if (staff) headers["X-Staff-Key"] = auth.get() || "";
  const res = await fetch(`${BASE_URL}${path}`, { method, headers, body: body && JSON.stringify(body) });
  if (!res.ok) {
    if (res.status === 401 && staff) auth.clear();
    const detail = (await res.json().catch(() => null))?.detail;
    const error = new Error(typeof detail === "string" ? detail : `Request failed (${res.status})`);
    error.status = res.status;
    throw error;
  }
  return res.status === 204 ? null : res.json();
}

export const api = {
  getCustomers: () => request("/customers?limit=500"),
  getOrders: () => request("/orders?limit=500"),
  getCalls: () => request("/calls"),
  getAnalyses: () => request("/analysis"),
  getHandoffCases: () => request("/analysis/handoff-cases"),
  getDailySummary: (reportDate) =>
    request(`/reports/daily-summary${reportDate ? `?report_date=${reportDate}` : ""}`),
  resolveCase: (id) => request(`/analysis/${id}/resolve`, { method: "POST" }),
  reopenCase: (id) => request(`/analysis/${id}/resolve`, { method: "DELETE" }),
  getCaseChat: (id) => request(`/analysis/${id}/chat`),
  replyToCase: (id, text) => request(`/analysis/${id}/reply`, { method: "POST", body: { text } }),
  createChatLink: (orderId) => request(`/chat/links/${orderId}`, { method: "POST" }),
  getChat: (token) => request(`/chat/t/${encodeURIComponent(token)}`, { staff: false }),
  sendChatMessage: (token, text) =>
    request(`/chat/t/${encodeURIComponent(token)}/messages`, { method: "POST", body: { text }, staff: false }),
};
