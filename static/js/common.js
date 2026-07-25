/* common.js
 * Shared helpers used across every page of the Clinic Management System:
 * fetch wrapper, toast notifications, session check, formatting helpers.
 */

async function apiRequest(url, options = {}) {
  const opts = Object.assign(
    { headers: { "Content-Type": "application/json" } },
    options
  );
  const res = await fetch(url, opts);
  let data;
  try {
    data = await res.json();
  } catch (e) {
    data = { success: false, message: "Unexpected server response." };
  }
  if (res.status === 401) {
    // Not authenticated -- send back to sign-in page.
    window.location.href = "/login";
    return data;
  }
  return data;
}

function showToast(message, type = "success") {
  let toast = document.getElementById("global-toast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "global-toast";
    toast.className = "toast";
    document.body.appendChild(toast);
  }
  toast.textContent = message;
  toast.className = "toast " + type;
  requestAnimationFrame(() => toast.classList.add("show"));
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => {
    toast.classList.remove("show");
  }, 3200);
}

function formatDate(dateStr) {
  if (!dateStr) return "-";
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;
  return d.toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" });
}

function formatDateTime(dateStr) {
  if (!dateStr) return "-";
  const d = new Date(dateStr.replace(" ", "T"));
  if (isNaN(d.getTime())) return dateStr;
  return d.toLocaleString("en-US", { year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

function formatCurrency(amount) {
  const n = Number(amount || 0);
  return "GHS " + n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function initials(first, last) {
  return ((first || "")[0] || "").toUpperCase() + ((last || "")[0] || "").toUpperCase();
}

/* --------------------------------------------------------------------
 * Session / sidebar bootstrapping for authenticated app pages
 * -------------------------------------------------------------------- */

async function requireSession() {
  const data = await apiRequest("/api/session");
  if (!data.authenticated) {
    window.location.href = "/login";
    return null;
  }
  const nameEl = document.getElementById("sidebar-user-name");
  const roleEl = document.getElementById("sidebar-user-role");
  if (nameEl) nameEl.textContent = data.user.full_name;
  if (roleEl) roleEl.textContent = data.user.role;

  // Hide admin-only nav items for non-administrators.
  if (data.user.role !== "Administrator") {
    document.querySelectorAll(".admin-only").forEach((el) => el.classList.add("hidden"));
  }
  return data.user;
}

function bindSignOut() {
  const btn = document.getElementById("btn-signout");
  if (!btn) return;
  btn.addEventListener("click", async () => {
    await apiRequest("/api/logout", { method: "POST" });
    window.location.href = "/login";
  });
}

function bindMobileNav() {
  const toggle = document.getElementById("mobile-nav-toggle");
  const sidebar = document.querySelector(".sidebar");
  if (!toggle || !sidebar) return;
  toggle.addEventListener("click", () => sidebar.classList.toggle("open"));
}

document.addEventListener("DOMContentLoaded", () => {
  bindSignOut();
  bindMobileNav();
});
