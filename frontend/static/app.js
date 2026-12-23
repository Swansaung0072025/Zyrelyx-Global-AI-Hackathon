"use strict";

const BASE = "";
let currentWorkflow = null;

const el = (id) => document.getElementById(id);

async function api(path, { method = "GET", body, headers = {} } = {}) {
  const opts = { method, headers: { "Content-Type": "application/json", ...headers } };
  if (body) opts.body = JSON.stringify(body);
  const res = await fetch(BASE + path, opts);
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`${res.status} ${text}`);
  }
  if (res.status === 204) return null;
  return res.json();
}

function setHealth(ok) {
  el("health").textContent = ok ? "backend reachable" : "backend unreachable";
  el("health").className = ok ? "badge ok" : "badge bad";
}

async function loadHealth() {
  try {
    await api("/health");
    setHealth(true);
  } catch (e) {
    setHealth(false);
  }
}

async function loadWorkspaces() {
  const ws = await api("/workspaces");
  const sel = el("workspace");
  sel.innerHTML = "";
  for (const w of ws) {
    const o = document.createElement("option");
    o.value = w.id;
    o.textContent = `${w.name} (${w.user_email})`;
    sel.appendChild(o);
  }
  return ws;
}

el("createWs").onclick = async () => {
  const name = el("wsName").value.trim();
  if (!name) return;
  await api("/workspaces", { method: "POST", body: { name, user_email: "demo@proofgrid.local" } });
  el("wsName").value = "";
  await loadWorkspaces();
};

el("addProject").onclick = async () => {
  const wsId = el("workspace").value;
  if (!wsId) { el("projStatus").textContent = "Create or select a workspace first."; return; }
  const name = el("projName").value.trim() || "submitted-project";
  const path = el("projPath").value.trim();
  const file = el("projZip").files[0];
  let source = path;
  try {
    if (file) {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(BASE + "/uploads", { method: "POST", body: fd });
      if (!res.ok) throw new Error(await res.text());
      const info = await res.json();
      source = info.saved_path;
    }
    if (!source) { el("projStatus").textContent = "Provide a project path under the allowed roots or upload a .zip."; return; }
    const proj = await api("/projects", { method: "POST", body: { workspace_id: wsId, name, source_path: source, kind: file ? "archive" : "path" } });
    el("projStatus").textContent = `Project added: ${proj.name} (${proj.kind})`;
    el("runBtn").disabled = false;
    currentProject = proj;
  } catch (e) {
    el("projStatus").textContent = `Error: ${e.message}`;
    el("runBtn").disabled = true;
    currentProject = null;
  }
};

let currentProject = null;

el("runBtn").onclick = async () => {
  if (!currentProject) return;
  el("runBtn").disabled = true;
  el("workflowView").classList.remove("hidden");
  el("taskList").innerHTML = "";
  el("reportArea").classList.add("hidden");
  el("approvalArea").classList.add("hidden");
  el("status").textContent = "Creating workflow…";
  try {
    const wf = await api("/workflows", { method: "POST", body: { project_id: currentProject.id } });
    currentWorkflow = wf;
    el("status").textContent = "Running workflow…";
    const result = await api(`/workflows/${wf.id}/run`, { method: "POST" });
    currentWorkflow = result;
    renderWorkflow(result);
    pollWorkflow(wf.id);
  } catch (e) {
    el("status").textContent = `Error: ${e.message}`;
    el("runBtn").disabled = false;
  }
};

el("cancelBtn").onclick = async () => {
  if (!currentWorkflow) return;
  await api(`/workflows/${currentWorkflow.id}/cancel`, { method: "POST" });
  el("status").textContent = "Cancellation requested.";
};

el("approveBtn").onclick = async () => {
  try {
    await api(`/workflows/${currentWorkflow.id}/approve`, { method: "POST", body: { action: "release_publish", decision: true, decided_by: "human" } });
    pollWorkflow(currentWorkflow.id);
  } catch (e) { el("status").textContent = `Error: ${e.message}`; }
};
el("rejectBtn").onclick = async () => {
  try {
    await api(`/workflows/${currentWorkflow.id}/approve`, { method: "POST", body: { action: "release_publish", decision: false, decided_by: "human" } });
    pollWorkflow(currentWorkflow.id);
  } catch (e) { el("status").textContent = `Error: ${e.message}`; }
};

async function pollWorkflow(id) {
  const wf = await api(`/workflows/${id}`);
  currentWorkflow = wf;
  renderWorkflow(wf);
  if (wf.status === "running" || wf.status === "pending") {
    setTimeout(() => pollWorkflow(id), 1500);
  }
}

function badge(status) {
  const map = { executed: "ok", verified: "ok", rejected: "bad", failed: "bad", awaiting_approval: "pending", running: "pending", pending: "pending", cancelled: "pending" };
  const cls = map[status] || "";
  return `<span class="badge ${cls}">${status}</span>`;
}

function renderWorkflow(wf) {
  el("statTasks").textContent = "—";
  el("statVerified").textContent = "—";
  el("statDecision").textContent = wf.status.toUpperCase();
  el("status").textContent = `Workflow ${wf.status}`;
  loadTasks(idOf(wf));
  loadEvidence(idOf(wf));
  loadEvents(idOf(wf));
}

function idOf(wf) { return wf.id; }

async function loadTasks(id) {
  const tasks = await api(`/workflows/${id}/tasks`);
  el("statTasks").textContent = tasks.length;
  const verified = tasks.filter(t => t.status === "verified" || t.status === "executed").length;
  el("statVerified").textContent = verified;
  const list = el("taskList");
  list.innerHTML = "";
  for (const t of tasks) {
    const li = document.createElement("li");
    li.className = "task";
    const nameDiv = document.createElement("div");
    const nameStrong = document.createElement("div");
    nameStrong.style.fontWeight = "600";
    nameStrong.textContent = t.agent_name;
    const errDiv = document.createElement("div");
    errDiv.className = "mono";
    errDiv.textContent = t.error || "";
    nameDiv.appendChild(nameStrong);
    nameDiv.appendChild(errDiv);
    const statusDiv = document.createElement("div");
    const cls = { executed: "ok", verified: "ok", rejected: "bad", failed: "bad", awaiting_approval: "pending", running: "pending", pending: "pending", cancelled: "pending" }[t.status] || "";
    const badgeSpan = document.createElement("span");
    badgeSpan.className = "badge " + cls;
    badgeSpan.textContent = t.status;
    statusDiv.appendChild(badgeSpan);
    const retryDiv = document.createElement("div");
    retryDiv.className = "mono";
    retryDiv.textContent = "retry " + t.retry_count;
    li.appendChild(nameDiv);
    li.appendChild(statusDiv);
    li.appendChild(retryDiv);
    list.appendChild(li);
  }
  const area = el("workflowView");
  area.classList.remove("hidden");
  if (wfStatusNeedsApproval(tasks)) {
    el("approvalArea").classList.remove("hidden");
  }
  if (tasks.some(t => t.status === "executed" && t.agent_name === "release_decision")) {
    showReport(id);
  }
}

let lastWorkflowId = null;
function wfStatusNeedsApproval(tasks) {
  return tasks.some(t => t.status === "awaiting_approval");
}

async function showReport(id) {
  const tasks = await api(`/workflows/${id}/tasks`);
  const dec = tasks.find(t => t.agent_name === "release_decision");
  if (!dec || !dec.output) return;
  const report = dec.output.report || dec.output;
  el("reportJson").textContent = JSON.stringify(report, null, 2);
  el("reportArea").classList.remove("hidden");
  el("approvalArea").classList.add("hidden");
}

async function loadEvidence(id) {
  const rows = await api(`/workflows/${id}/evidence`);
  const container = el("evidenceList");
  if (!rows.length) { container.textContent = "No evidence recorded yet."; return; }
  container.innerHTML = "";
  for (const e of rows) {
    const div = document.createElement("div");
    div.style = "border-bottom: 1px solid var(--border); padding: 6px 0; font-size: 12px; display: flex; justify-content: space-between; align-items: center;";
    const info = document.createElement("div");
    const kindDiv = document.createElement("div");
    kindDiv.style.fontWeight = "600";
    kindDiv.textContent = e.kind;
    const hashDiv = document.createElement("div");
    hashDiv.className = "mono";
    hashDiv.textContent = e.content_hash || "";
    info.appendChild(kindDiv);
    info.appendChild(hashDiv);
    const actions = document.createElement("div");
    const dl = document.createElement("a");
    dl.textContent = "⬇ Download";
    dl.href = `/evidence/${id}/${e.kind}`;
    dl.target = "_blank";
    dl.className = "small";
    actions.appendChild(dl);
    div.appendChild(info);
    div.appendChild(actions);
    container.appendChild(div);
  }
}

async function loadEvents(id) {
  const events = await api(`/workflows/${id}/events`);
  const box = el("eventLog");
  const lines = events.map((e) => {
    const t = (e.timestamp || "").replace("T", " ").slice(0, 19);
    return `${t}  ${e.type}  ${JSON.stringify(e.payload)}`;
  });
  box.textContent = lines.length ? lines.join("\n") : "no events yet";
}

el("shell").classList.remove("hidden");
loadHealth();
loadWorkspaces().catch((e) => { el("status").textContent = `Error loading workspaces: ${e.message}`; });
