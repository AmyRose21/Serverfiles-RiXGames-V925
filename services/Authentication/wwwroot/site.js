"use strict";

const view = document.getElementById("view");
const nav = document.getElementById("nav");
const menuBtn = document.getElementById("menuBtn");
const fmt = new Intl.NumberFormat("en");
const CLASSES = ["All", "Swordman", "Archer", "Blacksmith", "Mage", "Ninja", "Dualist"];

function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (key === "class") el.className = value;
    else if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (value !== false && value != null) el.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child == null || child === false) continue;
    el.append(child.nodeType ? child : document.createTextNode(String(child)));
  }
  return el;
}

async function api(path, options) {
  const response = await fetch("/api/web" + path, { credentials: "same-origin", ...options });
  let body = null;
  try { body = await response.json(); } catch { /* no body */ }
  if (!response.ok) throw Object.assign(new Error(body?.error || "error"), { status: response.status });
  return body;
}

function show(...nodes) {
  view.replaceChildren(...nodes);
  view.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

const loading = () => h("p", { class: "empty", role: "status" }, "Loading…");
const failure = (text) => h("p", { class: "error", role: "alert" }, text || "Could not load this. Please try again in a moment.");

function table(headers, rows) {
  return h("div", { class: "table-wrap" },
    h("table", {},
      h("thead", {}, h("tr", {}, headers.map(([label, num]) => h("th", { class: num ? "num" : "", scope: "col" }, label)))),
      h("tbody", {}, rows)));
}

const posCell = (n) => h("td", { class: "pos" + (n <= 3 ? " top" + n : "") }, "#" + n);

function pager(page, hasNext, go) {
  return h("div", { class: "pager" },
    h("button", { class: "btn", disabled: page <= 1, onclick: () => go(page - 1) }, "Previous"),
    h("span", {}, "Page " + page),
    h("button", { class: "btn", disabled: !hasNext, onclick: () => go(page + 1) }, "Next"));
}

// ---- pages ----

async function home() {
  show(loading());
  let summary = {};
  try { summary = await api("/resumen"); } catch { /* the home page works without the numbers */ }
  const stat = (value, label) => h("div", { class: "stat" }, h("b", {}, value == null ? "—" : fmt.format(value)), h("span", {}, label));
  show(
    h("section", { class: "hero" },
      h("h1", {}, "Welcome to ", h("span", {}, "RiXGames")),
      h("p", { class: "lead" }, "See who leads the ranking, how the clans are doing and check your account, all from the same data as the game.")),
    h("div", { class: "stats" },
      stat(summary.cuentas, "Accounts"), stat(summary.personajes, "Characters"), stat(summary.clanes, "Clans")),
    h("div", { class: "cards" },
      h("article", { class: "card" }, h("h3", {}, "Player ranking"), h("p", {}, "The top players by experience, overall or by class."), h("a", { class: "btn", href: "#/ranking" }, "View ranking")),
      h("article", { class: "card" }, h("h3", {}, "Clan ranking"), h("p", {}, "The clans with the most experience, and their members."), h("a", { class: "btn", href: "#/clans" }, "View clans")),
      h("article", { class: "card" }, h("h3", {}, "My account"), h("p", {}, "Your characters, gold and clan in one place."), h("a", { class: "btn primary", href: "#/account" }, "Log in"))));
}

async function ranking(state = { cls: -1, page: 1 }) {
  const body = h("div", {}, loading());
  const chips = CLASSES.map((name, i) => h("button", {
    class: "chip", "aria-pressed": String(state.cls === i - 1),
    onclick: () => ranking({ cls: i - 1, page: 1 }),
  }, name));
  show(h("h1", {}, "Player ranking"), h("div", { class: "toolbar", role: "group", "aria-label": "Filter by class" }, chips), body);
  try {
    const data = await api(`/ranking?pagina=${state.page}` + (state.cls >= 0 ? `&clase=${state.cls}` : ""));
    if (!data.filas.length) return body.replaceChildren(h("p", { class: "empty" }, "There are no players on this list yet."));
    const rows = data.filas.map((r) => h("tr", {},
      posCell(r.puesto), h("td", {}, r.nombre), h("td", {}, r.clase),
      h("td", { class: "num" }, r.nivel), h("td", { class: "num" }, fmt.format(r.exp)),
      h("td", { class: "num" }, `${r.victorias}/${r.derrotas}/${r.empates}`), h("td", {}, r.clan || "—")));
    body.replaceChildren(
      table([["#"], ["Player"], ["Class"], ["Level", 1], ["EXP", 1], ["W/L/D", 1], ["Clan"]], rows),
      pager(state.page, data.filas.length === data.tamano, (page) => ranking({ ...state, page })));
  } catch { body.replaceChildren(failure()); }
}

async function clans(page = 1) {
  const body = h("div", {}, loading());
  show(h("h1", {}, "Clan ranking"), body);
  try {
    const data = await api(`/clanes?pagina=${page}`);
    if (!data.filas.length) return body.replaceChildren(h("p", { class: "empty" }, "There are no clans yet."));
    const rows = data.filas.map((c) => h("tr", {},
      posCell(c.puesto),
      h("td", {}, h("a", { class: "link", href: "#/clans/" + c.id }, c.nombre)),
      h("td", {}, c.lider || "—"), h("td", { class: "num" }, c.miembros), h("td", { class: "num" }, fmt.format(c.exp))));
    body.replaceChildren(
      table([["#"], ["Clan"], ["Leader"], ["Members", 1], ["EXP", 1]], rows),
      pager(page, data.filas.length === data.tamano, (p) => clans(p)));
  } catch { body.replaceChildren(failure()); }
}

async function clan(id) {
  const body = h("div", {}, loading());
  show(h("p", {}, h("a", { class: "link", href: "#/clans" }, "← Clans")), body);
  try {
    const data = await api("/clanes/" + id);
    const rows = data.miembros.map((m) => h("tr", {},
      h("td", {}, m.nombre || "—", m.lider ? h("span", { class: "badge" }, " Leader") : null),
      h("td", { class: "num" }, fmt.format(m.puntos))));
    body.replaceChildren(
      h("h1", {}, data.clan.nombre),
      h("p", { class: "lead" }, `Leader: ${data.clan.lider || "—"} · EXP ${fmt.format(data.clan.exp)}` + (data.clan.creado ? ` · Founded ${data.clan.creado}` : "")),
      table([["Member"], ["Clan points", 1]], rows));
  } catch (e) { body.replaceChildren(failure(e.status === 404 ? "That clan does not exist." : undefined)); }
}

async function account() {
  show(loading());
  let me;
  try { me = await api("/yo"); } catch (e) {
    if (e.status === 401) return loginForm();
    return show(h("h1", {}, "My account"), failure());
  }
  const rows = me.personajes.map((c) => h("tr", {},
    h("td", {}, c.nombre), h("td", {}, c.clase), h("td", { class: "num" }, c.nivel),
    h("td", { class: "num" }, fmt.format(c.exp)), h("td", { class: "num" }, `${c.victorias}/${c.derrotas}/${c.empates}`),
    h("td", { class: "num" }, c.rangoTotal > 0 ? "#" + fmt.format(c.rangoTotal) : "—")));
  show(
    h("div", { class: "account-head" },
      h("h1", {}, me.cuenta),
      h("button", { class: "btn", onclick: async () => { try { await api("/salir", { method: "POST" }); } catch { /* ignore */ } location.hash = "#/"; route(); } }, "Log out")),
    h("div", { class: "stats" },
      h("div", { class: "stat" }, h("b", {}, fmt.format(me.oro)), h("span", {}, "Gold")),
      h("div", { class: "stat" }, h("b", {}, me.clan ? me.clan.nombre : "No clan"), h("span", {}, me.clan ? `Clan · ${fmt.format(me.clan.puntos)} of your points` : "Clan"))),
    h("h2", {}, "My characters"),
    rows.length ? table([["Name"], ["Class"], ["Level", 1], ["EXP", 1], ["W/L/D", 1], ["Rank", 1]], rows)
      : h("p", { class: "empty" }, "This account has no characters yet."));
}

function loginForm() {
  const message = h("p", { class: "msg", role: "alert" });
  const user = h("input", { type: "text", id: "u", maxlength: "16", autocomplete: "username", required: true });
  const pass = h("input", { type: "password", id: "p", maxlength: "128", autocomplete: "current-password", required: true });
  const submit = h("button", { class: "btn primary", type: "submit" }, "Log in");
  const form = h("form", { class: "panel" },
    h("label", { for: "u" }, "Game account", user),
    h("label", { for: "p" }, "Password", pass),
    submit, message);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    message.textContent = "";
    try {
      await api("/ingresar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ usuario: user.value, clave: pass.value }) });
      account();
    } catch (e) {
      message.textContent = { 401: "Wrong account or password.", 403: "This account is blocked.", 429: "Too many attempts. Please wait a minute." }[e.status] || "Could not log in. Please try again.";
      pass.value = "";
      submit.disabled = false;
    }
  });
  show(h("h1", {}, "My account"), h("p", { class: "lead" }, "Log in with the same account and password you use in the game."), form);
  user.focus();
}

// ---- routes ----

function route() {
  const path = (location.hash.replace(/^#\/?/, "") || "").split("/");
  const name = path[0];
  nav.classList.remove("open");
  menuBtn.setAttribute("aria-expanded", "false");
  for (const link of nav.querySelectorAll("a")) link.classList.toggle("active", link.dataset.route === name);
  if (name === "ranking") ranking();
  else if (name === "clans" && path[1]) clan(Number(path[1]) || 0);
  else if (name === "clans") clans();
  else if (name === "account") account();
  else home();
}

menuBtn.addEventListener("click", () => {
  const open = nav.classList.toggle("open");
  menuBtn.setAttribute("aria-expanded", String(open));
});
window.addEventListener("hashchange", route);
route();
