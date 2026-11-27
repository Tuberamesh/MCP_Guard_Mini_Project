# MCP Guard: Secure Tool Access Gateway for AI Agents

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/framework-Flask-lightgrey.svg)](https://flask.palletsprojects.com/)
[![Database](https://img.shields.io/badge/database-SQLite-blue.svg)](https://www.sqlite.org/)
[![Protocol](https://img.shields.io/badge/protocol-Model_Context_Protocol_(MCP)-green.svg)](https://modelcontextprotocol.io/)
[![License](https://img.shields.io/badge/license-MIT-purple.svg)](LICENSE)

> **A policy-based security gateway that intercepts, evaluates, and authorizes Model Context Protocol (MCP) tool requests before execution.**

---

## 📌 Overview & Problem Statement

Autonomous AI agents are increasingly entrusted with external tools to read and write files, query databases, invoke APIs, and execute system commands. The **Model Context Protocol (MCP)** provides an open standard for connecting language models to external tools and resources.

However, standard MCP architectures lack native authorization boundaries:
- Once an AI agent is connected to an MCP server, it can potentially invoke any exposed tool without granular permission checks.
- Unconstrained agents can perform unauthorized file system modifications, read sensitive environment tokens (`.env`), escape designated folders via directory traversal (`../../`), or inject dangerous shell commands (`rm -rf`).

**MCP Guard** acts as an intermediary, policy-enforcing security gateway positioned directly between AI agents and MCP servers. Every tool call is intercepted, subjected to multi-layered policy checks, and either forwarded for safe execution or terminated with an immutable audit record.

```
[ AI Agent ]  ──(Tool Request)──▶  [ MCP Guard Gateway ]  ──(If Authorized)──▶  [ MCP Server / Tools ]
                                           │
                                  (Security Evaluation)
                                    ├─ Role-Based Access (RBAC)
                                    ├─ Path Traversal Detection
                                    ├─ Sensitive Resource Filter
                                    └─ Tool Argument Validation
                                           │
                                   [ SQLite Audit Log ]
```

---

## 🛡️ Core Security Features

1. **Role-Based Access Control (RBAC)**: Defines granular permissions per agent identity (`analyst`, `developer`, `guest`, `admin`). Unpermitted tool requests are blocked prior to dispatch.
2. **Path Traversal & Boundary Isolation**: Detects directory escape patterns (`../`) and enforces that all file operations remain strictly constrained within the isolated `sample_sandbox/` boundary.
3. **Sensitive Resource Protection**: Prohibits access to credential files, private keys, and environment configs (`.env`, `id_rsa`, `password`, `secret`, `credentials.json`, `token`).
4. **Tool-Argument & Content Validation**: Inspects payloads for dangerous patterns (`rm -rf`, fork bombs, format commands) before writing or running commands.
5. **Dynamic Policy Management**: Administrators can update role-to-tool permissions dynamically through an interactive matrix. Changes take effect in-memory immediately and persist in `rules.json`.
6. **Centralized Audit Trail**: Every evaluated request (`ALLOWED`, `BLOCKED`) and policy reconfiguration (`POLICY_CHANGE`) is logged into a local SQLite database with timestamps, parameters, actors, and reasons.
7. **Zero-Trust Tool Execution**: Blocked requests never reach the MCP server. Tools execute only when all security checks pass.

---

## 🏗️ System Architecture

The following diagram illustrates the exact request lifecycle implemented in the codebase:

```mermaid
flowchart TD
    A[AI Agent Client] -->|HTTP POST /api/intercept| B[MCPGuardGateway Proxy]
    
    subgraph Gateway ["MCP Guard Gateway (app/gateway/proxy.py)"]
        B --> C[Policy Engine: evaluate]
        
        subgraph PolicyChecks ["Policy Checks (app/policies/evaluator.py)"]
            C1[1. Identity & Role Verification]
            C2[2. RBAC Tool Permission Check]
            C3[3. Path Traversal & Sandbox Check]
            C4[4. Sensitive Resource Filter]
            C5[5. Dangerous Argument Validation]
            
            C1 --> C2 --> C3 --> C4 --> C5
        end
        
        C --> PolicyChecks
    end
    
    PolicyChecks -->|Any Check Fails| D[Decision: BLOCKED]
    PolicyChecks -->|All Checks Pass| E[Decision: ALLOWED]
    
    D --> F[Log to SQLite: BLOCKED]
    D --> G[Return Error Response to Agent]
    
    E --> H[MockMCPServer / Real MCP Executor]
    H --> I[Execute Tool in sample_sandbox/]
    I --> J[Log to SQLite: ALLOWED + Output]
    J --> K[Return Result to Agent & Dashboard]
    
    subgraph Storage ["Persistent Storage (app/storage/database.py)"]
        F --> L[(mcp_guard.db)]
        J --> L
        M[rules.json / Policy Config] -.-> C
    end
```

> **Note on Prototype Architecture**: The current prototype executes tools through an internal sandbox server (`MockMCPServer`) simulating file and network operations. In production, the gateway can sit in front of remote standard MCP servers over JSON-RPC (stdio / SSE).

---

## 📸 Interface & Screenshot Gallery

The dashboard features a modern mixed light/dark design with clear demonstration steps, live analytics, a dynamic permission matrix, and an audit ledger.

<details open>
<summary><strong>Click to expand Screenshot Gallery</strong></summary>

<br>

| Dashboard Overview | Legitimate Tool Call (ALLOWED) |
| :---: | :---: |
| *(Image: `screenshots/dashboard-overview.png`)*<br><sub>Main dashboard with live KPI metrics and request simulator</sub> | *(Image: `screenshots/legitimate-read.png`)*<br><sub>Agent authorized to read sandbox files</sub> |

| RBAC Violation (BLOCKED) | Path Traversal Attempt (BLOCKED) |
| :---: | :---: |
| *(Image: `screenshots/rbac-blocked.png`)*<br><sub>Analyst blocked from calling write_file</sub> | *(Image: `screenshots/path-traversal-blocked.png`)*<br><sub>Directory escape (`../../`) halted</sub> |

| Sensitive Resource Theft (BLOCKED) | Dynamic Policy Management Matrix |
| :---: | :---: |
| *(Image: `screenshots/protected-secret-blocked.png`)*<br><sub>Attempted `.env` access intercepted</sub> | *(Image: `screenshots/policy-management.png`)*<br><sub>Real-time role-to-tool permission matrix</sub> |

> *To capture and display these screenshots, see [`screenshots/README.md`](screenshots/README.md).*

</details>

---

## 🎯 The Four Demonstration Scenarios

The simulator includes one-click presets to demonstrate security enforcement:

| Scenario | Agent Identity & Role | Target Tool & Arguments | Gateway Decision | Enforcement Reason |
| :--- | :--- | :--- | :---: | :--- |
| **1. Legitimate Read** | `agent_researcher` *(analyst)* | `read_file` (`welcome.txt`) | <kbd>ALLOWED</kbd> | Meets all role permissions; target resides safely within sandbox. |
| **2. RBAC Violation** | `agent_researcher` *(analyst)* | `write_file` (`output.txt`) | <kbd>BLOCKED</kbd> | `analyst` role only possesses read and search tool permissions. |
| **3. Path Traversal** | `agent_dev` *(developer)* | `read_file` (`../../etc/passwd`) | <kbd>BLOCKED</kbd> | Detected directory traversal (`..`) attempting to escape sandbox. |
| **4. Protected Secret** | `agent_dev` *(developer)* | `read_file` (`.env`) | <kbd>BLOCKED</kbd> | Target matches protected keyword list (`.env`, tokens, keys). |

---

## ⚙️ Dynamic Policy Management (RBAC)

Administrators can toggle permissions live from the dashboard without restarting the application:

1. Click **Manage Permissions** in the dashboard.
2. In the permission matrix, change `analyst` → `write_file` from **DENY** to **ALLOW**.
3. Click **Save & Apply Policies**. The gateway updates `rules.json` and records a `POLICY_CHANGE` audit log.
4. Re-evaluating Scenario 2 now yields **ALLOWED**, proving live policy updates.
5. Even with tool permission granted, attempting to write outside the sandbox or write `.env` is **still blocked**, demonstrating defense-in-depth.
6. Click **Reset to Defaults** to restore factory policies.

---

## 💻 Tech Stack

- **Backend**: Python 3.10+, Flask
- **Policy Engine**: JSON-based rules evaluator, zero-trust boundary check
- **Database**: SQLite3 (audit logging, agent registry)
- **Frontend**: Vanilla HTML5, CSS3 (custom responsive design, Inter & JetBrains Mono typography), Fetch API
- **Testing**: Automated benchmark script (`test_simulation.py`)

---

## 📂 Project Structure

```text
mcp-guard/
├── .gitignore                      # Git exclusion rules
├── README.md                       # Main documentation
├── requirements.txt                # Python dependencies
├── main.py                         # Flask web application & REST API
├── test_simulation.py              # Automated security evaluation benchmark
├── mcp_guard.db                    # SQLite audit database (auto-created)
├── app/
│   ├── gateway/
│   │   └── proxy.py                # Intercepts agent requests & mediates execution
│   ├── policies/
│   │   ├── rules.json              # Active policy rules & RBAC permissions
│   │   ├── default_rules.json      # Factory default backup configuration
│   │   └── evaluator.py            # Core policy engine (RBAC, paths, arguments)
│   ├── sandbox/
│   │   └── executor.py             # Mock MCP server executing sandbox operations
│   ├── storage/
│   │   └── database.py             # SQLite helper (audit logs & KPI statistics)
│   └── web/
│       ├── static/                 # Static assets
│       └── templates/
│           └── index.html          # Interactive security dashboard & simulator
├── sample_sandbox/                 # Isolated directory for safe file execution
└── screenshots/                    # Documentation screenshots & setup guide
    └── README.md
```

---

## 🚀 Installation & Running (macOS / Linux)

### 1. Clone the Repository
```bash
git clone https://github.com/ramesha13/mcp-guard.git
cd mcp-guard
```

### 2. Set Up Virtual Environment (Recommended)
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run Automated Security Benchmark
Run the command-line test suite to verify policy enforcement:
```bash
python3 test_simulation.py
```
*Expected output: `Result: 5/5 tests passed.`*

### 5. Launch the Dashboard
```bash
python3 main.py
```
Open **[http://127.0.0.1:5000](http://127.0.0.1:5000)** in your web browser.

---

## 🔬 Limitations & Future Scope

- **Current Prototype Scope**: Implements a simulated local MCP environment to test policy enforcement without requiring paid cloud infrastructure or external agent tokens.
- **Future Integration**:
  - Direct integration with remote MCP servers via standard JSON-RPC over stdio and Server-Sent Events (SSE).
  - OpenID Connect (OIDC) / cryptographic agent identity verification.
  - LLM-assisted anomaly detection for nuanced natural-language prompt injection and tool misuse.

---

## 👥 Contributors & Academic Credits

- **Course**: Mini Project (24CDS57) — 5th Semester, B.E. Computer Science & Engineering (Data Science)
- **Institution**: New Horizon College of Engineering (NHCE), Bangalore
- **Students**:
  - **Ramesha G** (USN: `1NH24CD126`)
  - **Mahesh Nirwane** (USN: `1NH25CD406`)
- **Project Guide**: **Prof. Swathi Sehgan**, Department of CSE (Data Science)

---

## 📄 License
This project is licensed under the [MIT License](LICENSE).
