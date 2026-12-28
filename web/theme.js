const root = document.documentElement;
const toggle = document.getElementById("theme-toggle");
const system = matchMedia("(prefers-color-scheme: dark)");
let preference;
try { preference = localStorage.getItem("crisp-theme"); } catch { /* private browsing */ }
function theme(dark) {
  root.dataset.theme = dark ? "dark" : "light";
  toggle.setAttribute("aria-pressed", String(dark));
  toggle.querySelector("use").setAttribute("href", dark ? "#icon-sun" : "#icon-moon");
  const label = dark ? "Switch to light mode" : "Switch to dark mode";
  toggle.title = label;
  toggle.setAttribute("aria-label", label);
}
theme(preference ? preference === "dark" : system.matches);
system.onchange = () => { if (!preference) theme(system.matches); };
toggle.onclick = () => {
  theme(root.dataset.theme !== "dark");
  preference = root.dataset.theme;
  try { localStorage.setItem("crisp-theme", preference); } catch { /* session only */ }
};
