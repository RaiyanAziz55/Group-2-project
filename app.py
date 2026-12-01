"""TriGuard classroom sandbox: deterministic analysis and approval workflow."""

from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address, ip_network
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).parent / "web"
SCOPE = ["10.20.0.0/16"]
RIGHTS = {
    "RED": {"read", "validate"},
    "BLUE": {"read", "write_detection"},
    "GREEN": {"read", "write_change"},
}
HIGH_IMPACT = {"validate", "write_change"}

ASSETS = [
    {"id": "VPN-01", "name": "Remote access gateway", "ip": "10.20.1.10", "criticality": 3},
    {"id": "FS-02", "name": "Operations file server", "ip": "10.20.4.22", "criticality": 4},
    {"id": "DC-01", "name": "Domain controller", "ip": "10.20.8.5", "criticality": 5},
]
EXPOSURES = [
    {"id": "EXP-01", "from": "VPN-01", "to": "FS-02", "technique": "T1133", "evidence": "Legacy VPN account can reach FS-02"},
    {"id": "EXP-02", "from": "FS-02", "to": "DC-01", "technique": "T1078", "evidence": "Overprivileged service credential on FS-02"},
]
TELEMETRY = [
    {"id": "EV-201", "time": "09:41:12", "host": "VPN-01", "kind": "Login", "detail": "Legacy account svc-ops authenticated from unusual source", "technique": "T1078", "severity": 7},
    {"id": "EV-202", "time": "09:42:08", "host": "FS-02", "kind": "Remote session", "detail": "svc-ops opened an administrative file share", "technique": "T1021", "severity": 8},
    {"id": "EV-203", "time": "09:43:19", "host": "FS-02", "kind": "Credential access", "detail": "Privileged service credential used after remote session", "technique": "T1078", "severity": 9},
]


def authorize(role: str, right: str, target: str, scope: list[str] = SCOPE) -> dict:
    """Fail closed on malformed targets, scopes, or rights."""
    if right not in RIGHTS.get(role, set()):
        return {"allowed": False, "needs_approval": False, "reason": "Right not granted to role"}
    try:
        address = ip_address(target)
        in_scope = any(address in ip_network(network, strict=False) for network in scope)
    except ValueError:
        return {"allowed": False, "needs_approval": False, "reason": "Invalid target or scope"}
    if not in_scope:
        return {"allowed": False, "needs_approval": False, "reason": "Target outside authorized scope"}
    return {"allowed": True, "needs_approval": right in HIGH_IMPACT, "reason": "Within authorized scope"}


def risk_score(exploitability: float, exposure: float, criticality: float) -> float:
    if any(not 0 <= value <= 10 for value in (exploitability, exposure, criticality)):
        raise ValueError("Risk factors must be between 0 and 10")
    return round(0.35 * exploitability + 0.25 * exposure + 0.40 * criticality, 1)


class DemoError(Exception):
    pass


class Demo:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.reset()

    def reset(self) -> None:
        with self.lock:
            self.stopped = False
            self.stage = "ready"
            self.incident = None
            self.path = None
            self.plan = None
            self.audit = []
            self._record("SYSTEM", "Scenario reset", "Sandbox is ready")

    def _record(self, actor: str, action: str, detail: str) -> None:
        previous = self.audit[-1]["hash"] if self.audit else "0" * 64
        entry = {
            "sequence": len(self.audit) + 1,
            "time": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
            "actor": actor,
            "action": action,
            "detail": detail,
            "previous_hash": previous,
        }
        entry["hash"] = hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest()
        self.audit.append(entry)

    def audit_valid(self) -> bool:
        previous = "0" * 64
        for entry in self.audit:
            body = {key: value for key, value in entry.items() if key != "hash"}
            if body["previous_hash"] != previous or hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != entry["hash"]:
                return False
            previous = entry["hash"]
        return True

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "stage": self.stage,
                "stopped": self.stopped,
                "scope": SCOPE,
                "assets": ASSETS,
                "telemetry": TELEMETRY,
                "incident": self.incident,
                "path": self.path,
                "plan": self.plan,
                "audit": self.audit,
                "audit_valid": self.audit_valid(),
            }

    def run(self) -> dict:
        with self.lock:
            if self.stopped:
                raise DemoError("Agents are stopped. Reset the scenario to continue.")
            if self.stage != "ready":
                raise DemoError("Analysis has already run. Reset the scenario to replay it.")
            alerts = [event for event in TELEMETRY if event["severity"] >= 7]
            if len(alerts) < 2:
                raise DemoError("Insufficient telemetry for an incident")
            self.incident = {
                "id": "INC-104", "title": "Legacy VPN account reached privileged file server",
                "confidence": "High", "status": "Investigating",
                "affected_assets": ["VPN-01", "FS-02"],
                "evidence_ids": [event["id"] for event in alerts],
                "timeline": alerts,
            }
            self._record("BLUE", "Incident correlated", "INC-104 from EV-201, EV-202 and EV-203")

            if EXPOSURES[0]["to"] != EXPOSURES[1]["from"]:
                raise DemoError("Exposure chain is inconsistent")
            self.path = {
                "id": "PATH-07", "title": "Remote access to domain administrator",
                "status": "Open", "score": risk_score(9, 8, 10),
                "nodes": ["VPN-01", "FS-02", "DC-01"],
                "steps": EXPOSURES,
                "evidence_ids": ["EXP-01", "EXP-02", "EV-201", "EV-203"],
                "detection_gap": "No alert covers the VPN-to-file-server exposure (T1133)",
            }
            self._record("RED", "Attack path found", "PATH-07; evidence EXP-01, EXP-02, EV-201, EV-203")

            self.plan = {
                "id": "RP-31", "title": "Disable legacy VPN access and rotate service credential",
                "target": "10.20.1.10", "impact": "High", "status": "Awaiting approval",
                "risk_before": self.path["score"], "risk_after": None,
                "proposed_actions": ["Disable legacy svc-ops VPN access", "Rotate the overprivileged FS-02 service credential"],
                "rollback": "Restore the account from the sandbox snapshot and revert the credential rotation",
                "source_ids": ["INC-104", "PATH-07"],
            }
            self.stage = "approval"
            self._record("GREEN", "Remediation proposed", "RP-31 requires a human decision before any simulated change")
            return self.snapshot()

    def decide(self, decision: str) -> dict:
        with self.lock:
            if self.stopped:
                raise DemoError("Agents are stopped. Reset the scenario to continue.")
            if self.stage != "approval" or not self.plan:
                raise DemoError("No plan is awaiting a decision")
            if decision not in {"approve", "reject"}:
                raise DemoError("Decision must be approve or reject")
            self.plan["status"] = "Approved" if decision == "approve" else "Rejected"
            self.stage = "approved" if decision == "approve" else "rejected"
            self._record("ANALYST", f"Plan {self.plan['status'].lower()}", "RP-31 human decision recorded")
            return self.snapshot()

    def verify(self) -> dict:
        with self.lock:
            if self.stopped:
                raise DemoError("Agents are stopped. Reset the scenario to continue.")
            if self.stage != "approved" or not self.plan or not self.path:
                raise DemoError("Verification requires an approved plan")
            gate = authorize("GREEN", "write_change", self.plan["target"])
            if not gate["allowed"] or not gate["needs_approval"]:
                raise DemoError("Policy denied the simulated change")
            self._record("GATEWAY", "Simulated change authorized", "RP-31 approved; target 10.20.1.10 in scope")
            self.path["status"] = "Broken in sandbox"
            self.plan["status"] = "Verified"
            self.plan["risk_after"] = risk_score(2, 2, 10)
            self.incident["status"] = "Contained in sandbox"
            self.stage = "verified"
            self._record("GREEN", "Risk reduction verified", "PATH-07 broken; score 9.2 to 5.2 in sandbox")
            return self.snapshot()

    def stop(self) -> dict:
        with self.lock:
            if not self.stopped:
                self.stopped = True
                self._record("ANALYST", "All agents stopped", "Further analysis and changes blocked until reset")
            return self.snapshot()


demo = Demo()


class Handler(BaseHTTPRequestHandler):
    def respond(self, status: int, data: dict) -> None:
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/state":
            return self.respond(200, demo.snapshot())
        if path == "/api/audit/verify":
            return self.respond(200, {"valid": demo.audit_valid()})
        if path not in {"/", "/styles.css", "/app.js"}:
            return self.respond(404, {"error": "Not found"})
        file = ROOT / ("index.html" if path == "/" else path.lstrip("/"))
        if not file.is_file():
            return self.respond(404, {"error": "Not found"})
        body = file.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}[file.suffix] + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= 1024:
                return self.respond(413, {"error": "Request size must be 0–1024 bytes"})
            payload = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object")
            route = urlparse(self.path).path
            if route == "/api/run":
                result = demo.run()
            elif route == "/api/decision":
                result = demo.decide(payload.get("decision"))
            elif route == "/api/verify":
                result = demo.verify()
            elif route == "/api/stop":
                result = demo.stop()
            elif route == "/api/reset":
                demo.reset()
                result = demo.snapshot()
            elif route == "/api/policy/check":
                result = authorize(payload.get("role", ""), payload.get("right", ""), payload.get("target", ""))
            else:
                return self.respond(404, {"error": "Not found"})
            self.respond(200, result)
        except (DemoError, ValueError, TypeError, AttributeError) as error:
            self.respond(400, {"error": str(error)})


if __name__ == "__main__":
    print("TriGuard sandbox: http://127.0.0.1:8000", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
