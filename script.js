const $ = id => document.getElementById(id);

// Якщо покласти своє фото в public/img/lighthouse.jpg — воно замінить SVG-сцену
const probe = new Image();
probe.onload = () => $("photo").classList.add("has-img");
probe.src = "img/lighthouse.jpg";

// Теми кольорів (запам'ятовуються)
function setTheme(t) {
  document.body.dataset.theme = t;
  document.querySelectorAll("#themes button").forEach(b => b.classList.toggle("on", b.dataset.t === t));
  try { localStorage.setItem("theme", t); } catch (e) {}
}
document.querySelectorAll("#themes button").forEach(b => b.addEventListener("click", () => setTheme(b.dataset.t)));
let saved = "sunset"; try { saved = localStorage.getItem("theme") || "sunset"; } catch (e) {}
setTheme(saved);

// Перемикання Sign in <-> Sign up
document.querySelectorAll("[data-go]").forEach(el =>
  el.addEventListener("click", () => {
    document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
    $(el.dataset.go).classList.add("active");
  })
);

// Показати / сховати пароль
document.querySelectorAll(".eye").forEach(btn =>
  btn.addEventListener("click", () => {
    const i = $(btn.dataset.target);
    i.type = i.type === "password" ? "text" : "password";
  })
);

// Індикатор надійності пароля
$("su-pass").addEventListener("input", e => {
  const p = e.target.value;
  let s = 0;
  if (p.length >= 8) s++; if (/[A-Z]/.test(p) && /[a-z]/.test(p)) s++; if (/\d/.test(p)) s++; if (/[^A-Za-z0-9]/.test(p)) s++;
  const bar = $("bar");
  bar.style.width = (p ? Math.max(s, 1) * 25 : 0) + "%";
  bar.style.background = ["#ff6b7a", "#ff6b7a", "#ffb84d", "#9be564", "#4be3a0"][s];
});

function show(el, text, ok) { el.textContent = text; el.className = "msg " + (ok ? "ok" : "err"); }

async function post(url, body) {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  return { ok: r.ok, data: await r.json() };
}

$("signup").addEventListener("submit", async e => {
  e.preventDefault();
  const msg = $("su-msg");
  const name = $("su-name").value.trim(), email = $("su-email").value.trim(), p1 = $("su-pass").value, p2 = $("su-pass2").value;
  if (!name || !email.includes("@")) return show(msg, "Введіть ім'я та коректний email", false);
  if (p1.length < 8) return show(msg, "Пароль — мінімум 8 символів", false);
  if (p1 !== p2) return show(msg, "Паролі не збігаються", false);
  if (!$("su-terms").checked) return show(msg, "Потрібно погодитись з умовами", false);
  const { ok, data } = await post("/api/register", { full_name: name, email, password: p1 });
  show(msg, data.message || data.error, ok);
});

$("signin").addEventListener("submit", async e => {
  e.preventDefault();
  const msg = $("si-msg");
  if (!$("si-email").value || !$("si-pass").value) return show(msg, "Заповніть усі поля", false);
  const { ok, data } = await post("/api/login", { email: $("si-email").value, password: $("si-pass").value });
  show(msg, data.message || data.error, ok);
});
