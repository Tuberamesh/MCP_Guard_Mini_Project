# MCP Guard — Screenshots Guide

This directory holds the interface and demonstration screenshots referenced in the main project `README.md`.

## Recommended Screenshots to Capture

Capture full-window browser screenshots of the local dashboard (`http://127.0.0.1:5000`) and save them with the following filenames:

| Filename | Description | How to Capture |
| :--- | :--- | :--- |
| `dashboard-overview.png` | Complete dashboard overview | Load the home page showing the top banner, KPI cards, simulator, and audit log. |
| `legitimate-read.png` | Legitimate tool call (ALLOWED) | Click Scenario 1 (`1. Legitimate Read`) and click **Evaluate Security**. Capture the green **ALLOWED** decision. |
| `rbac-blocked.png` | RBAC permission violation (BLOCKED) | Click Scenario 2 (`2. RBAC Violation`) and click **Evaluate Security**. Capture the red **BLOCKED** verdict explaining the role mismatch. |
| `path-traversal-blocked.png` | Directory traversal attempt (BLOCKED) | Click Scenario 3 (`3. Path Traversal`) and click **Evaluate Security**. Capture the red **BLOCKED** verdict detecting `../`. |
| `protected-secret-blocked.png` | Sensitive resource theft attempt (BLOCKED) | Click Scenario 4 (`4. Protected Secret`) and click **Evaluate Security**. Capture the red **BLOCKED** verdict protecting `.env`. |
| `policy-management.png` | Policy Management & RBAC Matrix | Click **Manage Permissions** at the top to expand the permission matrix table. |
| `audit-log.png` | Centralized Security Audit Log | Scroll to the bottom table showing recent timestamps, agents, tools, verdicts, and policy change records. |

> **Format Tip**: PNG format with standard desktop browser resolution (1280×800 or 1440×900) ensures clear readability in GitHub markdown.
