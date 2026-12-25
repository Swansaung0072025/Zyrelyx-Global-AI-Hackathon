"use strict";

const BASE = "";
let currentWorkflow = null;
let currentProject = null;

const el = (id) => document.getElementById(id);

async function api(path, { method = "GET", body, headers = {} } = {}) {
  const opts = { method, headers: { "Content-Type": "application/json", ...headers } };
  if (body) opts.body = JSON.stringify(body);
  const res = await fetch(BASE + path, opts);
  if (res.status === 401) {
    throw new Error("401 access key required. Reload the page and enter the shared key.");
  }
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
  let ws = await api("/workspaces");
  if (!ws.length) {
    await api("/workspaces", {
      method: "POST",
      body: { name: "demo", user_email: "demo@proofgrid.local" },
    });
    ws = await api("/workspaces");
  }
  const sel = el("workspace");
  const previous = sel.value;
  sel.innerHTML = "";
  for (const w of ws) {
    const o = document.createElement("option");
    o.value = w.id;
    o.textContent = `${w.name} (${w.user_email})`;
    sel.appendChild(o);
  }
  if (previous && ws.some((w) => w.id === previous)) sel.value = previous;
  return ws;
}

el("createWs").onclick = async () => {
  const name = el("wsName").value.trim();
  if (!name) return;
  try {
    await api("/workspaces", { method: "POST", body: { name, user_email: "demo@proofgrid.local" } });
    el("wsName").value = "";
    await loadWorkspaces();
  } catch (e) {
    el("status").textContent = `Error: ${e.message}`;
  }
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
      if (res.status === 401) throw new Error("401 access key required. Reload the page and enter the shared key.");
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

el("runBtn").onclick = async () => {
  await startWorkflow(currentProject);
};

async function startWorkflow(project) {
  if (!project) return;
  el("runBtn").disabled = true;
  el("workflowView").classList.remove("hidden");
  el("taskList").innerHTML = "";
  el("reportArea").classList.add("hidden");
  el("approvalArea").classList.add("hidden");
  el("status").textContent = "Creating workflow…";
  try {
    const wf = await api("/workflows", { method: "POST", body: { project_id: project.id } });
    currentWorkflow = wf;
    el("status").textContent = "Running workflow…";
    const result = await api(`/workflows/${wf.id}/run`, { method: "POST" });
    currentWorkflow = result;
    renderWorkflow(result);
    pollWorkflow(wf.id);
    loadHistory();
  } catch (e) {
    el("status").textContent = `Error: ${e.message}`;
    el("runBtn").disabled = false;
    loadHistory();
  }
}

async function runDemo(sourcePath, label) {
  const buttons = [el("demoClean"), el("demoDefective")];
  buttons.forEach((b) => { b.disabled = true; });
  el("demoStatus").textContent = `Starting ${label} demo…`;
  try {
    const ws = (await loadWorkspaces())[0];
    el("workspace").value = ws.id;
    const proj = await api("/projects", {
      method: "POST",
      body: { workspace_id: ws.id, name: label, source_path: sourcePath, kind: "path" },
    });
    currentProject = proj;
    el("projStatus").textContent = `Project added: ${proj.name} (${proj.kind})`;
    el("runBtn").disabled = false;
    await startWorkflow(proj);
    el("demoStatus").textContent = `Demo run: ${label} (${sourcePath})`;
  } catch (e) {
    el("demoStatus").textContent = `Error: ${e.message}`;
  } finally {
    buttons.forEach((b) => { b.disabled = false; });
  }
}

el("demoClean").onclick = () => runDemo("evaluation/fixtures/clean_project", "clean_project");
el("demoDefective").onclick = () => runDemo("evaluation/fixtures/defective_project", "defective_project");

el("cancelBtn").onclick = async () => {
  if (!currentWorkflow) return;
  try {
    await api(`/workflows/${currentWorkflow.id}/cancel`, { method: "POST" });
    el("status").textContent = "Cancellation requested.";
    pollWorkflow(currentWorkflow.id);
  } catch (e) {
    el("status").textContent = `Error: ${e.message}`;
  }
};

async function decide(decision) {
  if (!currentWorkflow) return;
  try {
    await api(`/workflows/${currentWorkflow.id}/approve`, {
      method: "POST",
      body: { action: "release_publish", decision, decided_by: "human" },
    });
    pollWorkflow(currentWorkflow.id);
  } catch (e) {
    el("status").textContent = `Error: ${e.message}`;
  }
}

el("approveBtn").onclick = () => decide(true);
el("rejectBtn").onclick = () => decide(false);

async function pollWorkflow(id) {
  try {
    const wf = await api(`/workflows/${id}`);
    currentWorkflow = wf;
    renderWorkflow(wf);
    if (wf.status === "running" || wf.status === "pending") {
      setTimeout(() => pollWorkflow(id), 1500);
    } else {
      loadHistory();
    }
  } catch (e) {
    el("status").textContent = `Error: ${e.message}`;
  }
}

function badgeClass(status) {
  return {
    executed: "ok",
    verified: "ok",
    rejected: "bad",
    failed: "bad",
    awaiting_approval: "pending",
    running: "pending",
    pending: "pending",
    cancelled: "pending",
    completed: "ok",
    blocked: "pending",
  }[status] || "";
}

function renderWorkflow(wf) {
  el("statTasks").textContent = "—";
  el("statVerified").textContent = "—";
  el("statDecision").textContent = wf.status.toUpperCase();
  el("status").textContent = `Workflow ${wf.status}`;
  loadTasks(wf.id);
  loadEvidence(wf.id);
  loadEvents(wf.id);
}

async function loadTasks(id) {
  const tasks = await api(`/workflows/${id}/tasks`);
  el("statTasks").textContent = tasks.length;
  const verified = tasks.filter((t) => t.status === "verified" || t.status === "executed").length;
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
    const badgeSpan = document.createElement("span");
    badgeSpan.className = "badge " + badgeClass(t.status);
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
  el("workflowView").classList.remove("hidden");
  if (tasks.some((t) => t.status === "awaiting_approval")) {
    el("approvalArea").classList.remove("hidden");
  }
  if (tasks.some((t) => t.status === "executed" && t.agent_name === "release_decision")) {
    showReport(id);
  }
}

async function showReport(id) {
  const tasks = await api(`/workflows/${id}/tasks`);
  const dec = tasks.find((t) => t.agent_name === "release_decision");
  if (!dec || !dec.output) return;
  const report = dec.output.report || dec.output;
  el("reportJson").textContent = JSON.stringify(report, null, 2);
  let dl = document.getElementById("reportDl");
  if (!dl) {
    dl = document.createElement("a");
    dl.id = "reportDl";
    dl.className = "small";
    dl.textContent = "⬇ Download report (Markdown)";
    el("reportArea").appendChild(dl);
  }
  dl.href = `/workflows/${id}/report`;
  dl.target = "_blank";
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

async function loadHistory() {
  const box = el("historyList");
  try {
    const rows = await api("/workflows?limit=20");
    if (!rows.length) { box.textContent = "No workflows yet."; return; }
    box.innerHTML = "";
    for (const w of rows) {
      const row = document.createElement("div");
      row.className = "hist-row";
      const status = document.createElement("span");
      status.className = "badge " + badgeClass(w.status);
      status.textContent = w.status;
      const name = document.createElement("span");
      name.className = "grow";
      name.style.fontWeight = "600";
      name.textContent = w.project_name || w.project_id;
      const decision = document.createElement("span");
      decision.textContent = w.decision ? `decision: ${w.decision}` : "";
      const when = document.createElement("span");
      when.className = "mono";
      when.textContent = (w.created_at || "").replace("T", " ").slice(0, 19);
      const view = document.createElement("button");
      view.className = "small";
      view.textContent = "View";
      view.onclick = () => openWorkflow(w.id);
      row.appendChild(status);
      row.appendChild(name);
      row.appendChild(decision);
      row.appendChild(when);
      row.appendChild(view);
      box.appendChild(row);
    }
  } catch (e) {
    box.textContent = `Error: ${e.message}`;
  }
}

async function openWorkflow(id) {
  try {
    const wf = await api(`/workflows/${id}`);
    currentWorkflow = wf;
    renderWorkflow(wf);
    if (wf.status === "running" || wf.status === "pending") pollWorkflow(id);
  } catch (e) {
    el("status").textContent = `Error: ${e.message}`;
  }
}

el("shell").classList.remove("hidden");
loadHealth();
loadWorkspaces().catch((e) => { el("status").textContent = `Error loading workspaces: ${e.message}`; });
loadHistory();
