// Starts the dashboard.

import { api } from "./api.js";
import { clearMessage, el, showMessage, showPage } from "./ui.js";

const status = el("span", { class: "badge" }, "Checking...");

async function checkServer() {
  clearMessage();
  status.className = "badge";
  status.textContent = "Checking...";
  try {
    await api("/health", { auth: false });
    status.className = "badge badge-success";
    status.textContent = "Online";
  } catch (error) {
    status.className = "badge badge-error";
    status.textContent = "Unavailable";
    showMessage(error.message, "error");
  }
}

document.getElementById("menu").append(
  el("a", { href: "/dashboard/", "aria-current": "page" }, "Overview"),
);

showPage(
  "Overview",
  el(
    "section",
    { class: "card" },
    el("h2", {}, "Welcome to APIForge"),
    el("p", { class: "muted" }, "Manage client apps, consumers, API keys and logs from here."),
    el(
      "div",
      { class: "row" },
      el("span", {}, "Server status"),
      status,
      el("button", { type: "button", class: "button button-light", onclick: checkServer }, "Check again"),
    ),
  ),
);

checkServer();
