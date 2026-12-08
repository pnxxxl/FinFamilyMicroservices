const API_BASE = import.meta.env.VITE_API_BASE || "/api";

export function getAccessToken() {
  return localStorage.getItem("finfamily_access") || "";
}

export function setAuthTokens(tokens) {
  localStorage.setItem("finfamily_access", tokens.access);
  localStorage.setItem("finfamily_refresh", tokens.refresh);
}

export function clearAuthTokens() {
  localStorage.removeItem("finfamily_access");
  localStorage.removeItem("finfamily_refresh");
}

async function request(path, options = {}) {
  const token = getAccessToken();
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    if (response.status === 401) {
      clearAuthTokens();
      if (window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    }
    const fieldError = data && typeof data === "object" && !("timestamp" in data)
      ? Object.values(data).flat(Infinity)?.[0] : "";
    const detail = data?.detail || data?.message || fieldError || "Не получилось выполнить действие. Проверьте данные и попробуйте еще раз.";
    throw new Error(detail);
  }
  return data;
}

export const api = {
  budgets: () => request("/budgets"),
  saveBudget: (payload) => request("/budgets", { method: "POST", body: JSON.stringify(payload) }),
  payments: () => request("/payments"),
  createPayment: (payload) => request("/payments", { method: "POST", headers: { "Idempotency-Key": crypto.randomUUID() }, body: JSON.stringify(payload) }),
  reminders: () => request("/reminders"),
  login: (payload) =>
    request("/users/auth/login/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  register: (payload) =>
    request("/users/auth/register/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  logout: () =>
    request("/users/auth/logout/", {
      method: "POST",
      body: JSON.stringify({}),
    }),
  bootstrap: () => request("/shared/bootstrap/"),
  dashboard: (monthOffset = 0) => request(`/transactions/dashboard/?month_offset=${monthOffset}`),
  analytics: (period = "month", dataType = "both") =>
    request(`/reports/analytics/?period=${period}&data_type=${dataType}`),
  createTransaction: (payload) =>
    request("/transactions/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateTransaction: (id, payload) =>
    request(`/transactions/${id}/`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  deleteTransaction: (id) =>
    request(`/transactions/${id}/`, {
      method: "DELETE",
    }),
  createCategory: (payload) =>
    request("/categories/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  createGoal: (payload) =>
    request("/goals/", {
      method: "POST",
      body: JSON.stringify({ ...payload, due_date: payload.due_date || null }),
    }),
  deleteGoal: (id) =>
    request(`/goals/${id}/`, {
      method: "DELETE",
    }),
  contributeGoal: (goalId, amount) =>
    request(`/goals/${goalId}/contribute/`, {
      method: "POST",
      body: JSON.stringify({ amount }),
    }),
  transfer: (payload) =>
    request("/wallets/transfer/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  setCardBalance: (balance) =>
    request("/wallets/card-balance/", {
      method: "POST",
      body: JSON.stringify({ balance }),
    }),
  updateProfile: (payload) =>
    request("/users/profile/update/", {
      method: "PATCH",
      body: payload,
    }),
  changePassword: (payload) =>
    request("/users/profile/change-password/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  createFamily: (payload) =>
    request("/users/family/create/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  joinFamily: (payload) =>
    request("/users/family/join/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  leaveFamily: () =>
    request("/users/family/leave/", {
      method: "POST",
      body: JSON.stringify({}),
    }),
  removeMember: (membershipId) =>
    request(`/users/family/members/${membershipId}/`, {
      method: "DELETE",
    }),
};
