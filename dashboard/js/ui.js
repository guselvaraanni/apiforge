// Small helpers for building the page.

// el("p", { class: "muted" }, "Hello")
// Text is never treated as HTML, so data from the API is safe to show.
export function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (name.startsWith("on")) {
      node.addEventListener(name.slice(2), value);
    } else if (value !== false && value !== null && value !== undefined) {
      node.setAttribute(name, value === true ? "" : value);
    }
  }
  node.append(...children.flat().filter((child) => child !== null && child !== undefined && child !== false));
  return node;
}

export function showPage(title, ...content) {
  document.title = `${title} | APIForge`;
  document.getElementById("page-title").textContent = title;
  const note = document.getElementById("page-note");
  if (note) note.textContent = title === "Overview" ? "Live numbers from the last 7 days" : "Gateway control center";
  document.getElementById("page").replaceChildren(...content);
}

// type is "success" or "error".
export function showMessage(text, type = "success") {
  const box = document.getElementById("message");
  box.className = `alert alert-${type}`;
  box.textContent = text;
  box.hidden = false;
}

export function clearMessage() {
  document.getElementById("message").hidden = true;
}
