let state;
let toastTimer;
const $ = (selector) => document.querySelector(selector);
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (character) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[character]);

async function request(path, payload) {
  const response = await fetch(path, payload === undefined ? undefined : {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}

function showToast(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 4000);
}

async function action(path, payload = {}) {
  try {
    state = await request(path, payload);
    render();
  } catch (error) {
    showToast(error.message);
  }
}

function setView(name) {
  if (!["overview", "investigation", "approvals", "audit"].includes(name)) name = "overview";
  document.querySelectorAll(".view").forEach((view) => view.classList.toggle("active", view.id === name));
  document.querySelectorAll(".nav-link").forEach((link) => link.classList.toggle("active", link.dataset.view === name));
  $("#breadcrumb-current").textContent = {overview: "Overview", investigation: "Investigation", approvals: "Approvals", audit: "Audit trail"}[name];
  if (location.hash !== `#${name}`) history.replaceState(null, "", `#${name}`);
}

function renderMetrics() {
  const metrics = [
    ["Attack paths", state.path?.status === "Open" ? 1 : 0, state.path ? state.path.status : "No analysis yet"],
    ["Incidents", state.incident ? 1 : 0, state.incident?.status || "No analysis yet"],
    ["Awaiting approval", state.plan?.status === "Awaiting approval" ? 1 : 0, "Human decision required"],
    ["Risk score", state.path ? state.plan?.risk_after ?? state.path.score : "—", state.plan?.risk_after ? `Down from ${state.plan.risk_before}` : "0–10 scale"]
  ];
  $("#metrics").innerHTML = metrics.map(([label, value, note]) => `<div class="metric"><div class="metric-label">${label}</div><div class="metric-value">${value}</div><div class="metric-note">${escapeHtml(note)}</div></div>`).join("");
  $("#incident-nav-count").textContent = state.incident ? "1" : "0";
  $("#approval-nav-count").textContent = state.plan?.status === "Awaiting approval" ? "1" : "0";
}

function renderPath() {
  const path = state.path;
  $("#path-status").textContent = path?.status || "Awaiting analysis";
  if (!path) {
    $("#path-visual").innerHTML = `<div class="empty">Run analysis to connect observed activity with known exposures in the authorized sandbox.</div>`;
    return;
  }
  const verified = path.status !== "Open";
  const nodes = path.nodes.map((id) => state.assets.find((asset) => asset.id === id));
  $("#path-visual").innerHTML = `<div class="path-map ${verified ? "verified" : ""}" aria-label="Attack path from VPN gateway through file server to domain controller">${nodes.map((asset, index) => `${index ? '<div class="path-edge" aria-hidden="true"></div>' : ""}<div class="path-node"><small>${asset.id}</small><strong>${escapeHtml(asset.name)}</strong></div>`).join("")}</div><div class="path-caption"><strong>${escapeHtml(path.title)}</strong><br>${path.steps.map((step) => escapeHtml(step.technique)).join(" · ")} · Evidence ${path.evidence_ids.join(", ")}<br><span class="path-score ${verified ? "verified" : ""}">${verified ? "Broken in sandbox" : `Risk ${path.score} / 10`}</span></div>`;
}

function renderWorkflow() {
  const reached = {ready: 0, approval: 3, approved: 4, rejected: 3, verified: 5}[state.stage];
  const rows = [
    ["Telemetry ingested", "Sample events from VPN and file server"],
    ["Blue correlated incident", "Three events form an evidence timeline"],
    ["Red traced attack path", "Two exposures connect three assets"],
    ["Human decision", state.stage === "rejected" ? "Plan rejected; no change applied" : "High impact plan waits at gateway"],
    ["Green verified outcome", "Risk reassessed after approved change"]
  ];
  $("#workflow").innerHTML = rows.map(([title, detail], i) => `<div class="workflow-row ${i < reached ? "done" : i === reached ? "current" : ""}"><span class="workflow-dot"></span><div>${title}<span>${detail}</span></div></div>`).join("");
}

function renderSummaries() {
  $("#incident-summary").innerHTML = state.incident ? `<p class="summary-title">${escapeHtml(state.incident.title)}</p><div class="summary-meta"><span class="badge">${state.incident.id}</span> · ${state.incident.confidence} confidence · ${state.incident.evidence_ids.length} evidence records<br><strong>Status:</strong> ${state.incident.status}</div>` : `<div class="empty">No incident assessment yet. Run analysis to correlate sample telemetry.</div>`;
  $("#plan-summary").innerHTML = state.plan ? `<p class="summary-title">${escapeHtml(state.plan.title)}</p><div class="summary-meta"><span class="badge ${state.plan.status === "Verified" ? "green" : "amber"}">${state.plan.status}</span> · High impact · ${state.plan.id}<br><strong>Rollback:</strong> ${escapeHtml(state.plan.rollback)}</div>` : `<div class="empty">Green will propose a plan after the incident and attack path are available.</div>`;
}

function renderInvestigation() {
  $("#telemetry-list").innerHTML = state.telemetry.map((event) => `<div class="timeline-event"><div class="timeline-time">${event.time}</div><div><strong>${escapeHtml(event.kind)} · ${event.host}</strong><p>${escapeHtml(event.detail)}</p><span class="record-id">${event.id} · ${event.technique} · severity ${event.severity}/10</span></div></div>`).join("");
  $("#evidence-detail").innerHTML = state.path ? `<div class="detail-block"><h3>${state.incident.id} · Blue assessment</h3><p>${escapeHtml(state.incident.title)}. Correlated from <code>${state.incident.evidence_ids.join(", ")}</code>; confidence ${state.incident.confidence.toLowerCase()}.</p></div>${state.path.steps.map((step) => `<div class="detail-block"><h3>${step.id} · ${step.from} to ${step.to}</h3><p>${escapeHtml(step.evidence)}. Technique <code>${step.technique}</code>.</p></div>`).join("")}<div class="detail-block"><h3>Detection gap</h3><p>${escapeHtml(state.path.detection_gap)}</p></div>` : `<div class="empty">The sample records are ready. Run analysis to build an incident and identify the path and detection gap.</div>`;
}

function renderApprovals() {
  if (!state.plan) {
    $("#approval-detail").innerHTML = `<div class="panel"><div class="empty">No plan is pending. Run analysis to generate a reviewable remediation plan.</div></div>`;
    return;
  }
  const plan = state.plan;
  $("#approval-detail").innerHTML = `<div class="approval-grid"><section class="panel"><div class="panel-head"><div><p class="section-kicker">${plan.id} · Green agent</p><h2>${escapeHtml(plan.title)}</h2></div><span class="badge ${plan.status === "Verified" ? "green" : plan.status === "Rejected" ? "red" : "amber"}">${plan.status}</span></div><div class="plan-field"><span>Proposed sandbox actions</span><ol class="plan-list">${plan.proposed_actions.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ol></div><div class="plan-field"><span>Operational impact</span><strong>High · Identity and access changes</strong></div><div class="plan-field"><span>Rollback</span><strong>${escapeHtml(plan.rollback)}</strong></div><div class="plan-field"><span>Source evidence</span><strong>${plan.source_ids.join(" · ")}</strong></div><div class="approval-actions">${plan.status === "Awaiting approval" ? `<button class="button primary" data-action="approve" type="button">Approve plan</button><button class="button danger-button" data-action="reject" type="button">Reject plan</button>` : ""}${plan.status === "Approved" ? `<button class="button primary" data-action="verify" type="button">Apply and verify in sandbox</button>` : ""}</div></section><aside class="panel"><div class="panel-head"><div><p class="section-kicker">Expected outcome</p><h2>Risk reassessment</h2></div></div><div class="risk-comparison"><div><small>Before</small><strong>${plan.risk_before}</strong></div><span class="separator">→</span><div><small>After verification</small><strong>${plan.risk_after ?? "—"}</strong></div></div><p class="impact-note">The gateway requires an explicit human decision. Approval alone does not apply the change; the next step is a separate simulated action with a new policy check.</p></aside></div>`;
}

function renderAudit() {
  $("#audit-integrity").textContent = state.audit_valid ? "Hash chain valid" : "Hash chain invalid";
  $("#audit-integrity").style.color = state.audit_valid ? "var(--green)" : "var(--red)";
  $("#audit-count").textContent = `${state.audit.length} ${state.audit.length === 1 ? "record" : "records"}`;
  $("#audit-list").innerHTML = [...state.audit].reverse().map((entry) => `<div class="audit-row"><time>${entry.time}</time><div><strong>${escapeHtml(entry.action)}</strong><p>${escapeHtml(entry.detail)}</p><div class="audit-hash" title="SHA-256 hash">#${entry.sequence} · ${entry.hash.slice(0, 24)}…</div></div><span class="actor">${entry.actor}</span></div>`).join("");
}

function render() {
  renderMetrics(); renderPath(); renderWorkflow(); renderSummaries(); renderInvestigation(); renderApprovals(); renderAudit();
  $("#run-button").disabled = state.stage !== "ready" || state.stopped;
  $("#stop-button").disabled = state.stopped;
  $("#system-status").textContent = state.stopped ? "Agents stopped" : state.stage === "verified" ? "Verified" : state.stage === "ready" ? "Ready" : "In progress";
  $("#system-status").classList.toggle("stopped", state.stopped);
}

document.addEventListener("click", (event) => {
  const view = event.target.closest("[data-go]")?.dataset.go;
  if (view) setView(view);
  const clicked = event.target.closest("[data-action]")?.dataset.action;
  if (clicked === "approve" || clicked === "reject") action("/api/decision", {decision: clicked});
  if (clicked === "verify") action("/api/verify");
});
document.querySelectorAll(".nav-link").forEach((link) => link.addEventListener("click", () => setView(link.dataset.view)));
$("#run-button").addEventListener("click", () => action("/api/run"));
$("#stop-button").addEventListener("click", () => action("/api/stop"));
$("#reset-button").addEventListener("click", () => action("/api/reset"));
$("#check-scope").addEventListener("click", async () => {
  try {
    const result = await request("/api/policy/check", {role: "RED", right: "validate", target: $("#target-input").value.trim()});
    const element = $("#policy-result");
    element.className = `policy-result ${result.allowed ? "allowed" : "denied"}`;
    element.textContent = `${result.allowed ? "Allowed with human approval" : "Blocked"} · ${result.reason}`;
  } catch (error) { showToast(error.message); }
});
$("#verify-audit").addEventListener("click", async () => {
  try { const result = await request("/api/audit/verify"); showToast(result.valid ? "Audit hash chain verified" : "Audit hash chain failed verification"); }
  catch (error) { showToast(error.message); }
});
request("/api/state").then((data) => { state = data; render(); setView(location.hash.slice(1)); }).catch((error) => showToast(error.message));
