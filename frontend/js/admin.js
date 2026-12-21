const API_BASE = "/api/v1";
const TOKEN_STORAGE_KEY = "nexoai_access_token";

const state = {
  token: sessionStorage.getItem(TOKEN_STORAGE_KEY) || "",
  user: null,
  activeView: "dashboard",
  projects: [],
  selectedProjectId: "",
  modules: [],
};

function setFeedback(elementId, message, type = "error") {
  const el = document.getElementById(elementId);
  if (!el) return;
  if (!message) {
    el.className = "alert hidden";
    el.textContent = "";
    return;
  }
  el.className = `alert alert-${type}`;
  el.textContent = message;
}

async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (state.token) {
    headers.Authorization = `Bearer ${state.token}`;
  }
  if (options.body && !(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const response = await fetch(path, { ...options, headers });
  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const detail =
      payload?.error?.message ||
      payload?.detail ||
      `Error HTTP ${response.status}`;
    if (response.status === 401 && state.token) {
      logout();
    }
    throw new Error(detail);
  }

  return payload;
}

function showAuth() {
  document.getElementById("auth-section").classList.remove("hidden");
  document.getElementById("app-section").classList.add("hidden");
}

function showApp() {
  document.getElementById("auth-section").classList.add("hidden");
  document.getElementById("app-section").classList.remove("hidden");
}

function logout() {
  state.token = "";
  state.user = null;
  state.projects = [];
  state.selectedProjectId = "";
  sessionStorage.removeItem(TOKEN_STORAGE_KEY);
  showAuth();
}

async function loadProfileAndInit() {
  if (!state.token) {
    showAuth();
    return;
  }

  try {
    const me = await apiFetch(`${API_BASE}/auth/me`);
    state.user = me.data;
    document.getElementById("sidebar-user-name").textContent = state.user.full_name;
    document.getElementById("sidebar-user-email").textContent = state.user.email;
    showApp();
    await switchView(state.activeView);
  } catch {
    logout();
  }
}

async function switchView(viewName) {
  state.activeView = viewName;
  setFeedback("global-feedback", "");
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === viewName);
  });
  document.querySelectorAll(".view-panel").forEach((panel) => {
    panel.classList.toggle("hidden", panel.id !== `view-${viewName}`);
  });

  if (viewName === "dashboard") await renderDashboard();
  if (viewName === "projects") await renderProjects();
  if (viewName === "members") await renderMembersView();
  if (viewName === "apikeys") await renderApiKeysView();
  if (viewName === "modules") await renderModules();
  if (viewName === "settings") renderSettings();
}

async function renderDashboard() {
  const [health, info, summary] = await Promise.all([
    apiFetch("/health"),
    apiFetch(`${API_BASE}/info`),
    apiFetch(`${API_BASE}/modules/summary`),
  ]);

  const s = summary.data;
  document.getElementById("metric-health").textContent = health.status.toUpperCase();
  document.getElementById("metric-version").textContent = info.version;
  document.getElementById("metric-modules-active").textContent = `${s.active} / ${s.total}`;
  document.getElementById("metric-modules-pending").textContent = s.pending;

  const dbCard = document.getElementById("db-status-card");
  if (state.user?.is_superuser) {
    dbCard.classList.remove("hidden");
    try {
      const dbRes = await apiFetch(`${API_BASE}/system/database`);
      const d = dbRes.data;
      document.getElementById("db-status-body").textContent =
        `Motor: ${d.engine} | Estado: ${d.status} | Tablas (${d.total_tables}): ${d.tables.join(", ")}`;
    } catch (err) {
      document.getElementById("db-status-body").textContent = err.message;
    }
  } else {
    dbCard.classList.add("hidden");
  }
}

async function refreshProjectsList() {
  const res = await apiFetch(`${API_BASE}/projects`);
  state.projects = res.data || [];
  if (!state.selectedProjectId && state.projects.length > 0) {
    state.selectedProjectId = state.projects[0].id;
  }
}

async function renderProjects() {
  await refreshProjectsList();
  const tbody = document.getElementById("projects-tbody");
  tbody.innerHTML = "";

  if (state.projects.length === 0) {
    tbody.innerHTML = '<tr><td colspan="4">No hay proyectos registrados.</td></tr>';
    return;
  }

  for (const project of state.projects) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${escapeHtml(project.name)}</strong><br><small>${escapeHtml(project.id)}</small></td>
      <td>${escapeHtml(project.description || "-")}</td>
      <td><span class="badge badge-${project.status === "active" ? "active" : "inactive"}">${escapeHtml(project.status)}</span></td>
      <td>
        <button class="btn btn-secondary btn-sm" data-action="toggle" data-id="${project.id}" data-status="${project.status}">
          ${project.status === "active" ? "Desactivar" : "Activar"}
        </button>
        <button class="btn btn-danger btn-sm" data-action="delete" data-id="${project.id}">Eliminar</button>
      </td>
    `;
    tbody.appendChild(tr);
  }
}

async function renderMembersView() {
  await refreshProjectsList();
  populateProjectSelect("members-project-select");
  await loadMembersForSelectedProject();
}

async function loadMembersForSelectedProject() {
  const select = document.getElementById("members-project-select");
  const tbody = document.getElementById("members-tbody");
  tbody.innerHTML = "";

  if (!select.value) {
    tbody.innerHTML = '<tr><td colspan="3">Selecciona un proyecto primero.</td></tr>';
    return;
  }

  state.selectedProjectId = select.value;
  try {
    const res = await apiFetch(`${API_BASE}/projects/${select.value}/members`);
    const members = res.data || [];
    if (members.length === 0) {
      tbody.innerHTML = '<tr><td colspan="3">Sin miembros registrados.</td></tr>';
      return;
    }
    for (const member of members) {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${escapeHtml(member.user_id)}</td>
        <td><span class="badge badge-active">${escapeHtml(member.role)}</span></td>
        <td>
          ${member.role !== "owner" ? `<button class="btn btn-danger btn-sm" data-remove-member="${member.user_id}">Quitar</button>` : "-"}
        </td>
      `;
      tbody.appendChild(tr);
    }
  } catch (err) {
    setFeedback("global-feedback", err.message, "error");
  }
}

async function renderApiKeysView() {
  await refreshProjectsList();
  populateProjectSelect("apikeys-project-select");
  await loadApiKeysForSelectedProject();
}

async function loadApiKeysForSelectedProject() {
  const select = document.getElementById("apikeys-project-select");
  const tbody = document.getElementById("apikeys-tbody");
  tbody.innerHTML = "";

  if (!select.value) {
    tbody.innerHTML = '<tr><td colspan="5">Selecciona un proyecto primero.</td></tr>';
    return;
  }

  state.selectedProjectId = select.value;
  try {
    const res = await apiFetch(`${API_BASE}/projects/${select.value}/api-keys`);
    const keys = res.data || [];
    if (keys.length === 0) {
      tbody.innerHTML = '<tr><td colspan="5">Sin API Keys creadas.</td></tr>';
      return;
    }
    for (const key of keys) {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><strong>${escapeHtml(key.name)}</strong><br><small>${escapeHtml(key.key_id)}</small></td>
        <td>${escapeHtml((key.scopes || []).join(", "))}</td>
        <td><span class="badge badge-${key.is_active ? "active" : "revoked"}">${key.is_active ? "Activa" : "Revocada"}</span></td>
        <td>${escapeHtml(String(key.expires_at).slice(0, 10))}</td>
        <td>
          ${key.is_active ? `<button class="btn btn-danger btn-sm" data-revoke-key="${key.id}">Revocar</button>` : "-"}
        </td>
      `;
      tbody.appendChild(tr);
    }
  } catch (err) {
    setFeedback("global-feedback", err.message, "error");
  }
}

async function renderModules() {
  const res = await apiFetch(`${API_BASE}/modules`);
  state.modules = res.data || [];
  const tbody = document.getElementById("modules-tbody");
  tbody.innerHTML = "";

  for (const mod of state.modules) {
    const badgeClass = mod.status === "active" ? "active" : "pending";
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${escapeHtml(mod.name)}</strong><br><small>${escapeHtml(mod.id)}</small></td>
      <td>${escapeHtml(mod.category)}</td>
      <td>${escapeHtml(mod.description)}</td>
      <td><span class="badge badge-${badgeClass}">${escapeHtml(mod.status)}</span></td>
    `;
    tbody.appendChild(tr);
  }
}

function renderSettings() {
  if (!state.user) return;
  document.getElementById("settings-id").textContent = state.user.id;
  document.getElementById("settings-name").textContent = state.user.full_name;
  document.getElementById("settings-email").textContent = state.user.email;
  document.getElementById("settings-role").textContent = state.user.is_superuser
    ? "Superusuario"
    : "Usuario estandar";
}

function populateProjectSelect(selectId) {
  const select = document.getElementById(selectId);
  select.innerHTML = "";
  for (const project of state.projects) {
    const opt = document.createElement("option");
    opt.value = project.id;
    opt.textContent = project.name;
    if (project.id === state.selectedProjectId) {
      opt.selected = true;
    }
    select.appendChild(opt);
  }
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("tab-login").addEventListener("click", () => {
    document.getElementById("tab-login").classList.add("active");
    document.getElementById("tab-register").classList.remove("active");
    document.getElementById("login-form").classList.remove("hidden");
    document.getElementById("register-form").classList.add("hidden");
    setFeedback("auth-feedback", "");
  });

  document.getElementById("tab-register").addEventListener("click", () => {
    document.getElementById("tab-register").classList.add("active");
    document.getElementById("tab-login").classList.remove("active");
    document.getElementById("register-form").classList.remove("hidden");
    document.getElementById("login-form").classList.add("hidden");
    setFeedback("auth-feedback", "");
  });

  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    setFeedback("auth-feedback", "");
    const formData = new FormData();
    formData.append("username", document.getElementById("login-email").value.trim());
    formData.append("password", document.getElementById("login-password").value);

    try {
      const data = await apiFetch(`${API_BASE}/auth/login`, {
        method: "POST",
        body: formData,
      });
      state.token = data.access_token;
      sessionStorage.setItem(TOKEN_STORAGE_KEY, state.token);
      await loadProfileAndInit();
    } catch (err) {
      setFeedback("auth-feedback", err.message, "error");
    }
  });

  document.getElementById("register-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    setFeedback("auth-feedback", "");
    try {
      await apiFetch(`${API_BASE}/auth/register`, {
        method: "POST",
        body: JSON.stringify({
          full_name: document.getElementById("register-name").value.trim(),
          email: document.getElementById("register-email").value.trim(),
          password: document.getElementById("register-password").value,
        }),
      });
      setFeedback("auth-feedback", "Cuenta creada. Ahora puedes iniciar sesion.", "success");
      document.getElementById("tab-login").click();
    } catch (err) {
      setFeedback("auth-feedback", err.message, "error");
    }
  });

  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  document.getElementById("logout-btn").addEventListener("click", logout);

  document.getElementById("create-project-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiFetch(`${API_BASE}/projects`, {
        method: "POST",
        body: JSON.stringify({
          name: document.getElementById("project-name").value.trim(),
          description: document.getElementById("project-desc").value.trim(),
        }),
      });
      e.target.reset();
      setFeedback("global-feedback", "Proyecto creado correctamente.", "success");
      await renderProjects();
    } catch (err) {
      setFeedback("global-feedback", err.message, "error");
    }
  });

  document.getElementById("projects-tbody").addEventListener("click", async (e) => {
    const btn = e.target.closest("button");
    if (!btn) return;
    const { action, id, status } = btn.dataset;
    try {
      if (action === "toggle") {
        const nextStatus = status === "active" ? "inactive" : "active";
        await apiFetch(`${API_BASE}/projects/${id}`, {
          method: "PATCH",
          body: JSON.stringify({ status: nextStatus }),
        });
      } else if (action === "delete") {
        await apiFetch(`${API_BASE}/projects/${id}`, { method: "DELETE" });
      }
      await renderProjects();
    } catch (err) {
      setFeedback("global-feedback", err.message, "error");
    }
  });

  document.getElementById("members-project-select").addEventListener("change", loadMembersForSelectedProject);
  document.getElementById("add-member-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const projectId = document.getElementById("members-project-select").value;
    try {
      await apiFetch(`${API_BASE}/projects/${projectId}/members`, {
        method: "POST",
        body: JSON.stringify({
          user_id: document.getElementById("member-user-id").value.trim(),
          role: document.getElementById("member-role").value,
        }),
      });
      e.target.reset();
      setFeedback("global-feedback", "Miembro agregado.", "success");
      await loadMembersForSelectedProject();
    } catch (err) {
      setFeedback("global-feedback", err.message, "error");
    }
  });

  document.getElementById("members-tbody").addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-remove-member]");
    if (!btn) return;
    const projectId = document.getElementById("members-project-select").value;
    try {
      await apiFetch(`${API_BASE}/projects/${projectId}/members/${btn.dataset.removeMember}`, {
        method: "DELETE",
      });
      await loadMembersForSelectedProject();
    } catch (err) {
      setFeedback("global-feedback", err.message, "error");
    }
  });

  document.getElementById("apikeys-project-select").addEventListener("change", loadApiKeysForSelectedProject);
  document.getElementById("create-apikey-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const projectId = document.getElementById("apikeys-project-select").value;
    try {
      const res = await apiFetch(`${API_BASE}/projects/${projectId}/api-keys`, {
        method: "POST",
        body: JSON.stringify({
          name: document.getElementById("apikey-name").value.trim(),
          scopes: [document.getElementById("apikey-scope").value],
          expires_in_days: Number(document.getElementById("apikey-days").value || 30),
        }),
      });
      e.target.reset();
      const createdBox = document.getElementById("created-apikey-box");
      createdBox.classList.remove("hidden");
      document.getElementById("created-apikey-value").textContent = res.data.api_key;
      await loadApiKeysForSelectedProject();
    } catch (err) {
      setFeedback("global-feedback", err.message, "error");
    }
  });

  document.getElementById("apikeys-tbody").addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-revoke-key]");
    if (!btn) return;
    const projectId = document.getElementById("apikeys-project-select").value;
    try {
      await apiFetch(`${API_BASE}/projects/${projectId}/api-keys/${btn.dataset.revokeKey}`, {
        method: "DELETE",
      });
      await loadApiKeysForSelectedProject();
    } catch (err) {
      setFeedback("global-feedback", err.message, "error");
    }
  });

  loadProfileAndInit();
});
