// Starts the dashboard: login, menu and pages.

import { api, clearTokens, isLoggedIn, refreshToken, saveTokens } from "./api.js";
import { clearMessage, el, showMessage, showPage } from "./ui.js";

const ALL = ["super_admin", "app_admin", "viewer"];
const ADMINS = ["super_admin", "app_admin"];
const REFRESH_MS = 10000;

// The menu depends on the role. Pages after Overview are filled in later.
const PAGES = [
  { id: "overview", label: "Overview", roles: ALL, show: showOverview },
  { id: "client-apps", label: "Client apps", roles: ["super_admin"] },
  { id: "users", label: "Users", roles: ADMINS },
  { id: "services", label: "Services", roles: ALL },
  { id: "consumers", label: "Consumers", roles: ALL },
  { id: "plans", label: "Plans and limits", roles: ALL },
  { id: "logs", label: "Request logs", roles: ALL },
  { id: "audit-logs", label: "Audit logs", roles: ALL },
  { id: "console", label: "Test console", roles: ALL },
];

const ROLE_NAMES = {
  super_admin: "Super admin",
  app_admin: "App admin",
  viewer: "Viewer",
};

let user = null;
let refreshTimer = null;

function pagesFor(role) {
  return PAGES.filter((page) => page.roles.includes(role));
}

function currentPage() {
  return location.hash.slice(1);
}

function stopRefresh() {
  clearInterval(refreshTimer);
  refreshTimer = null;
}

function showLogin(text) {
  user = null;
  stopRefresh();
  document.getElementById("app-screen").hidden = true;
  document.getElementById("login-screen").hidden = false;
  document.title = "Log in | APIForge";
  document.getElementById("password").value = "";

  const error = document.getElementById("login-error");
  error.hidden = !text;
  error.textContent = text || "";
  document.getElementById("email").focus();
}

async function logIn(event) {
  event.preventDefault();
  const button = event.target.querySelector("button");
  button.disabled = true;
  document.getElementById("login-error").hidden = true;

  try {
    const data = await api("/auth/login", {
      method: "POST",
      body: {
        email: document.getElementById("email").value,
        password: document.getElementById("password").value,
      },
      auth: false,
    });
    saveTokens(data);
    startApp(data.user);
  } catch (error) {
    showLogin(error.message);
  } finally {
    button.disabled = false;
  }
}

async function logOut() {
  try {
    await api("/auth/logout", { method: "POST", body: { refresh: refreshToken() }, auth: false });
  } catch {
    // The local session still ends if the server can't cancel the token.
  }
  clearTokens();
  history.replaceState(null, "", location.pathname);
  showLogin();
}

function showMenu() {
  const page = currentPage();
  document.getElementById("menu").replaceChildren(
    ...pagesFor(user.role).map((item) =>
      el("a", { href: `#${item.id}`, "aria-current": item.id === page ? "page" : null }, item.label),
    ),
  );
}

function stat(label, value) {
  return el(
    "article",
    { class: "card" },
    el("div", { class: "stat-label" }, label),
    el("div", { class: "stat-value" }, String(value)),
  );
}

function table(headers, rows) {
  return el(
    "div",
    { class: "table-wrap" },
    el(
      "table",
      {},
      el("thead", {}, el("tr", {}, headers.map((header) => el("th", {}, header)))),
      el(
        "tbody",
        {},
        rows.length
          ? rows.map((row) => el("tr", {}, row.map((cell) => el("td", {}, String(cell)))))
          : el("tr", {}, el("td", { colspan: headers.length, class: "muted" }, "No traffic yet.")),
      ),
    ),
  );
}

function renderOverview(data) {
  const updated = new Date().toLocaleTimeString();
  showPage(
    "Overview",
    el(
      "div",
      { class: "row" },
      el("span", { class: "live" }, "Live"),
      el("span", { class: "muted" }, `Updated ${updated}. Refreshes every 10 seconds.`),
    ),
    el(
      "section",
      { class: "stats" },
      stat("Requests", data.total_requests),
      stat("Success rate", data.total_requests ? `${(100 - data.error_rate).toFixed(1)}%` : "—"),
      stat("Failed", data.failed_requests),
      stat("Avg response", data.total_requests ? `${data.avg_duration_ms} ms` : "—"),
      stat("Client apps", data.counts.client_apps),
      stat("Consumers", data.counts.consumers),
      stat("Active keys", data.counts.active_api_keys),
      stat("Endpoints", data.counts.endpoints),
    ),
    el(
      "section",
      { class: "split" },
      el(
        "article",
        { class: "card" },
        el("h2", {}, "Busiest consumers"),
        table(
          ["Consumer", "App", "Requests", "Failed"],
          data.requests_per_consumer.map((row) => [
            row.name, row.client_app_name || "—", row.request_count, row.failed_requests,
          ]),
        ),
      ),
      el(
        "article",
        { class: "card" },
        el("h2", {}, "Status codes"),
        table(
          ["Status", "Requests"],
          data.requests_per_status.map((row) => [row.status, row.request_count]),
        ),
      ),
    ),
  );
}

async function loadOverview() {
  if (!user || currentPage() !== "overview") return;
  try {
    renderOverview(await api("/analytics/overview"));
    clearMessage();
  } catch (error) {
    showMessage(error.message, "error");
  }
}

function showOverview() {
  showPage("Overview", el("section", { class: "card" }, el("p", { class: "muted" }, "Loading live numbers...")));
  loadOverview();
  refreshTimer = setInterval(loadOverview, REFRESH_MS);
}

function showCurrentPage() {
  if (!user) return;

  const allowed = pagesFor(user.role);
  const page = allowed.find((item) => item.id === currentPage());
  if (!page) {
    location.hash = allowed[0].id;
    return;
  }

  stopRefresh();
  clearMessage();
  showMenu();
  if (page.show) {
    page.show();
  } else {
    showPage(page.label, el("section", { class: "card" }, el("p", { class: "muted" }, "This page comes next.")));
  }
}

function startApp(profile) {
  user = profile;
  document.getElementById("login-screen").hidden = true;
  document.getElementById("app-screen").hidden = false;
  document.getElementById("account").replaceChildren(
    el("span", { class: "muted" }, user.full_name || user.email),
    el("span", { class: "badge" }, ROLE_NAMES[user.role]),
    el("button", { type: "button", class: "button button-light", onclick: logOut }, "Log out"),
  );
  if (!currentPage()) location.hash = "overview";
  showCurrentPage();
}

async function start() {
  document.getElementById("login-form").addEventListener("submit", logIn);
  window.addEventListener("hashchange", showCurrentPage);
  window.addEventListener("session-expired", () => showLogin("Your session has ended. Log in again."));

  if (!isLoggedIn()) {
    showLogin();
    return;
  }
  try {
    startApp(await api("/auth/profile"));
  } catch (error) {
    showLogin(error.message);
  }
}

start();
