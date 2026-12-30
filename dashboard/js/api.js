// Talks to the management API and keeps the login tokens.

const API_URL = "/api/v1";

export class ApiError extends Error {
  constructor(status, code, message, details = null) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

// sessionStorage forgets the tokens when the tab is closed.
export function saveTokens({ access, refresh }) {
  sessionStorage.setItem("access", access);
  sessionStorage.setItem("refresh", refresh);
}

export function clearTokens() {
  sessionStorage.removeItem("access");
  sessionStorage.removeItem("refresh");
}

export function refreshToken() {
  return sessionStorage.getItem("refresh");
}

export function isLoggedIn() {
  return Boolean(refreshToken());
}

function buildUrl(path, query = {}) {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(query)) {
    if (value !== "" && value !== null && value !== undefined) {
      params.set(name, value);
    }
  }
  const text = params.toString();
  return API_URL + path + (text ? `?${text}` : "");
}

async function send(url, method, body, auth) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const access = sessionStorage.getItem("access");
  if (auth && access) headers.Authorization = `Bearer ${access}`;

  try {
    return await fetch(url, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "network_error", "Can't reach the server. Check that it is running.");
  }
}

async function readJson(response) {
  if (response.status === 204) return null;
  try {
    return await response.json();
  } catch {
    // Crashes and unknown URLs can come back as HTML.
    return null;
  }
}

// Turns { email: ["Required."] } into "email: Required."
function describeDetails(details, field = "") {
  if (details && typeof details === "object") {
    const isList = Array.isArray(details);
    return Object.entries(details)
      .map(([key, value]) => describeDetails(value, isList ? field : key))
      .join(" ");
  }
  const name = field && field !== "non_field_errors" ? `${field.replaceAll("_", " ")}: ` : "";
  return name + details;
}

function toError(status, data) {
  const error = data?.error;
  if (!error) {
    return new ApiError(status, "server_error", `The server returned an error (${status}).`);
  }
  const message = error.details ? describeDetails(error.details) : error.message;
  return new ApiError(status, error.code, message, error.details);
}

async function renewAccess() {
  const refresh = refreshToken();
  if (!refresh) return false;

  const response = await send(buildUrl("/auth/refresh"), "POST", { refresh }, false);
  if (response.ok) {
    sessionStorage.setItem("access", (await response.json()).access);
    return true;
  }
  // A server problem shouldn't log the user out.
  if (response.status >= 500) throw toError(response.status, null);

  clearTokens();
  window.dispatchEvent(new Event("session-expired"));
  return false;
}

// Example: await api("/client-apps", { method: "POST", body: { name: "ShopEasy" } })
export async function api(path, { method = "GET", body, query, auth = true } = {}) {
  const url = buildUrl(path, query);
  let response = await send(url, method, body, auth);

  if (response.status === 401 && auth && (await renewAccess())) {
    response = await send(url, method, body, auth);
  }

  const data = await readJson(response);
  if (!response.ok) throw toError(response.status, data);
  return data;
}
