/* Light or dark, shared by every page. Loaded in <head> so a dark page never flashes light first. */
"use strict";
function savedTheme() { try { return localStorage.getItem("kz-theme") === "dark" ? "dark" : "light"; } catch (e) { return "light"; } }
function paintTheme(t) {
  document.documentElement.dataset.theme = t;
  document.querySelectorAll(".theme-seg button").forEach(b => { b.classList.toggle("on", b.dataset.t === t); b.setAttribute("aria-pressed", b.dataset.t === t); });
  const m = document.querySelector('meta[name="theme-color"]'); if (m) m.content = t === "dark" ? "#10241e" : "#0f766e";
}
function setTheme(t) { try { localStorage.setItem("kz-theme", t); } catch (e) { } paintTheme(t); }
paintTheme(savedTheme());
document.addEventListener("DOMContentLoaded", () => paintTheme(savedTheme()));
document.addEventListener("click", e => { const b = e.target.closest(".theme-seg button"); if (b) setTheme(b.dataset.t); });
window.addEventListener("storage", e => { if (e.key === "kz-theme") paintTheme(savedTheme()); });
