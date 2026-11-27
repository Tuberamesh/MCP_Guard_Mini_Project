# MCP Guard: Secure Tool Access For AI Agents

**Mini Project Prototype**
- **Course**: 24CDS57 (Mini Project - 5th Sem B, CSE-DS)
- **Institution**: New Horizon College of Engineering
- **Students**: Ramesha G (1NH24CD126), Mahesh Nirwane (1NH25CD406)
- **Guide**: Prof. Swathi Sehgan

---

## 🎯 Overview
MCP Guard is a lightweight, policy-based security gateway designed to intercept, inspect, and authorize AI-agent tool requests (via the Model Context Protocol pattern) before they execute on external environments or tools.

### Core Features in Prototype
1. **Role-Based Access Control (RBAC)**: Defines role-level tool permissions (`analyst`, `developer`, `guest`, `admin`).
2. **Path Traversal & Sandboxing Protection**: Restricts all file interactions strictly within a designated sandbox (`sample_sandbox/`), preventing directory escape attacks (`../../`).
3. **Sensitive Resource Protection**: Automatically blocks requests attempting to access sensitive tokens, `.env`, `id_rsa`, passwords, or system files.
4. **Tool-Argument & Content Validation**: Disallows execution containing dangerous commands (`rm -rf`, fork-bombs, etc.).
5. **Centralized Audit Logging**: Logs all decisions (`ALLOWED` / `BLOCKED`), reasons, timestamps, and outputs into a local SQLite database (`mcp_guard.db`).
6. **Local Security Dashboard**: A dark-mode web dashboard with preset test scenarios to simulate agent attacks and inspect real-time audit records.

---

## 📁 Project Structure
```text
mcp-guard/
├── app/
│   ├── gateway/
│   │   ├── proxy.py           # Core gateway interceptor
│   ├── policies/
│   │   ├── rules.json         # Security rules & role definitions
│   │   └── evaluator.py       # Policy evaluation engine
│   ├── sandbox/
│   │   └── executor.py        # Mock MCP tool execution server
│   ├── storage/
│   │   └── database.py        # SQLite schema & audit logger
│   └── web/
│       ├── templates/
│       │   └── index.html     # Interactive prototype dashboard
│       └── static/
├── sample_sandbox/            # Isolated file execution sandbox
├── main.py                    # Flask application entry point
├── test_simulation.py         # Automated security evaluation benchmark
├── requirements.txt           # Python dependencies
└── README.md
```

---

## 🚀 How to Run the Prototype

### 1. Install Dependencies
```bash
cd ~/Desktop/mcp-guard
pip install -r requirements.txt
```

### 2. Run Policy Evaluation Test Cases (CLI)
You can directly run the security policy evaluation suite:
```bash
python3 test_simulation.py
```
This tests:
- ✅ Legitimate read operation (Allowed)
- 🚫 RBAC violation (Blocked)
- 🚨 Path traversal attempt (Blocked)
- 🔒 Sensitive file access (`.env`) (Blocked)
- 💣 Dangerous command injection (`rm -rf`) (Blocked)

### 3. Launch Local Dashboard
Start the local gateway dashboard:
```bash
python3 main.py
```
Open **http://127.0.0.1:5000** in your web browser. You can click on the preset attack buttons to simulate agent requests and see live audit logs.
