# TriGuard classroom sandbox

A small, working demonstration of the Red → Blue → Green security loop described in the team's Deliverable 1 and 2 reports. It uses synthetic records from the fictional Northgate Logistics case study. It does not scan, change, or connect to real systems.

## Run

Requires Python 3.10 or newer. No packages or credentials are needed.

```bash
python3 app.py
```

Open <http://127.0.0.1:8000>. Run the checks with `python3 -m unittest discover -s tests -v`.

## Presentation walkthrough

1. Begin on **Overview** and state the scope: a scoped, auditable sandbox workflow, with human approval for high impact actions.
2. Select **Run analysis**. Blue correlates three telemetry records into INC-104. Red chains two exposure records into PATH-07. Green creates RP-31.
3. Open **Investigation** to show the event timeline, evidence IDs, ATT&CK technique labels, a detection gap, and the source code in `Demo.run`.
4. Under **Scope guard**, check `10.20.1.10` and then `192.0.2.10`. Show `authorize` in `app.py`: in scope validation still needs approval; outside scope is blocked.
5. Open **Approvals**. Explain the impact and rollback. Select **Approve plan**, then **Apply and verify in sandbox**. The path changes to broken and the risk score falls from 9.2 to 5.2. Show `Demo.decide` and `Demo.verify`.
6. Open **Audit trail** and select **Verify chain**. Show `_record` and `audit_valid` in source. Optionally reset and demonstrate **Stop agents**, which blocks a new run.
7. Close with the test results and limits below.

## Architecture and scope

The browser calls a Python standard library HTTP server. `Demo` owns an in-memory scenario and state transitions. `authorize` is a role and CIDR policy gate. The browser renders the API state. A SHA-256 chain detects modification to the in-memory audit records. The only write operation changes this simulation's memory; reset starts the scenario again.

| Report requirement | Demonstrated behavior |
| --- | --- |
| BLUE-FR-01, 03, 04, 07 | Telemetry correlation, incident assessment, timeline, evidence IDs |
| RED-FR-03, 04, 05, 07 | Multi-step path, ATT&CK labels, detection gap, evidence |
| GREEN-FR-01, 02, 03, 07, 09 | Findings feed a scored plan, approval, sandbox verification |
| CORE-FR-02, 04, 05, 06, 11 | Role rights, scope guard, approval gate, stop control |
| GOV-FR-02, 07 | Review/reject/approve and traceable decisions |

This is a proof of concept, not a completed implementation of every requirement in the reports. There is no AI model, external telemetry connector, authentication, signed agent messaging, durable database, production action, or real detection evaluation. Approval is a simulated analyst decision in a single-user local session. The risk score is an illustrative weighted formula, not a validated operational measure. The audit chain detects changes in memory but is not a durable, signed audit system.

For the final report, label the diagram with processes 1.0–6.0 as the **Level-0 DFD**, update the static skeleton section to describe this demo, and reconcile requirement IDs cited in the acceptance criteria with the SRS.
