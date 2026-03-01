// ── Constants ─────────────────────────────────────────────────────────────────
const API = "http://127.0.0.1:5000";

// ── Utility Functions ─────────────────────────────────────────────────────────

function showAlert(id, message, type = "error") {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = "";
  // Add icon
  const icon = type === "success" ? "✅" : type === "info" ? "ℹ️" : "❌";
  el.innerHTML = `${icon} ${message}`;
  el.className = `alert alert-${type} show`;
  setTimeout(() => el.classList.remove("show"), 6000);
}

function hideAlert(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove("show");
}

function setLoading(show) {
  const overlay = document.getElementById("loadingOverlay");
  if (overlay) {
    overlay.classList.toggle("show", show);
  }
}

function setButtonLoading(btn, loading, originalText) {
  if (loading) {
    btn.disabled = true;
    btn.dataset.originalText = btn.innerHTML;
    btn.innerHTML = `<span class="spinner" style="width:18px;height:18px;border-width:2px;display:inline-block;vertical-align:middle;margin-right:6px;"></span> Processing...`;
  } else {
    btn.disabled = false;
    btn.innerHTML = btn.dataset.originalText || originalText || "Submit";
  }
}

function validateEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

function showFieldError(fieldId, message) {
  const field = document.getElementById(fieldId);
  const errEl = document.getElementById(`${fieldId}Error`);
  if (field) field.classList.add("error");
  if (errEl) {
    errEl.textContent = message;
    errEl.classList.add("show");
  }
}

function clearFieldError(fieldId) {
  const field = document.getElementById(fieldId);
  const errEl = document.getElementById(`${fieldId}Error`);
  if (field) field.classList.remove("error");
  if (errEl) errEl.classList.remove("show");
}

function clearAllErrors(...fieldIds) {
  fieldIds.forEach(id => clearFieldError(id));
}

function storeUser(user) {
  localStorage.setItem("ra_user", JSON.stringify(user));
}

function getStoredUser() {
  try {
    return JSON.parse(localStorage.getItem("ra_user"));
  } catch { return null; }
}

function clearUser() {
  localStorage.removeItem("ra_user");
  localStorage.removeItem("ra_last_analysis");
}

function storeAnalysis(data) {
  localStorage.setItem("ra_last_analysis", JSON.stringify(data));
}

function getStoredAnalysis() {
  try {
    return JSON.parse(localStorage.getItem("ra_last_analysis"));
  } catch { return null; }
}

function requireAuth(redirectTo = "login.html") {
  const user = getStoredUser();
  if (!user) {
    window.location.href = redirectTo;
    return null;
  }
  return user;
}

// ── Navbar Setup ──────────────────────────────────────────────────────────────

function setupNavbar(activePage) {
  const user = getStoredUser();
  const navLinks = document.getElementById("navLinks");
  if (!navLinks) return;

  const loggedOutLinks = `
    <li><a href="login.html" class="${activePage === 'login' ? 'active' : ''}">Login</a></li>
    <li><a href="register.html" class="btn-nav ${activePage === 'register' ? 'active' : ''}">Register</a></li>
  `;

  const loggedInLinks = `
    <li><a href="upload.html" class="${activePage === 'upload' ? 'active' : ''}">Upload</a></li>
    <li><a href="result.html" class="${activePage === 'result' ? 'active' : ''}">Results</a></li>
    <li><a href="insights.html" class="${activePage === 'insights' ? 'active' : ''}">Insights</a></li>
    <li><a href="recommendations.html" class="${activePage === 'recommendations' ? 'active' : ''}">Tips</a></li>
    <li><span class="user-badge">👤 ${user ? user.full_name.split(" ")[0] : ""}</span></li>
    <li><a href="#" class="btn-nav" onclick="logout(); return false;">Logout</a></li>
  `;

  navLinks.innerHTML = user ? loggedInLinks : loggedOutLinks;
}

async function logout() {
  try {
    await fetch(`${API}/logout`, { method: "POST", credentials: "include" });
  } catch (e) { /* ignore */ }
  clearUser();
  window.location.href = "login.html";
}

// ── API Helpers ───────────────────────────────────────────────────────────────

async function apiPost(endpoint, data) {
  const res = await fetch(`${API}${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(data)
  });
  return res.json();
}

async function apiGet(endpoint) {
  const res = await fetch(`${API}${endpoint}`, {
    credentials: "include"
  });
  return res.json();
}
