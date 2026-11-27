import os
from flask import Flask, render_template, request, jsonify
from app.gateway.proxy import MCPGuardGateway
from app.storage.database import init_db, get_recent_logs, get_agents, get_stats, log_audit

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SANDBOX_DIR = os.path.join(BASE_DIR, "sample_sandbox")

# Prepare sample sandbox files
os.makedirs(SANDBOX_DIR, exist_ok=True)
with open(os.path.join(SANDBOX_DIR, "welcome.txt"), "w") as f:
    f.write("Hello from MCP Guard sandbox! This is a benign data file accessible to authorized roles.")

# Initialize SQLite database
init_db()

# Initialize Gateway
gateway = MCPGuardGateway(sandbox_root=SANDBOX_DIR)

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "app", "web", "templates"),
    static_folder=os.path.join(BASE_DIR, "app", "web", "static")
)

@app.route("/")
def dashboard():
    return render_template("index.html")

@app.route("/api/intercept", methods=["POST"])
def intercept_tool_call():
    data = request.get_json() or {}
    agent_id = data.get("agent_id", "unknown")
    agent_role = data.get("agent_role", "guest")
    tool_name = data.get("tool_name", "")
    arguments = data.get("arguments", {})

    result = gateway.handle_request(
        agent_id=agent_id,
        agent_role=agent_role,
        tool_name=tool_name,
        arguments=arguments
    )
    return jsonify(result)

@app.route("/api/audit-logs", methods=["GET"])
def audit_logs():
    logs = get_recent_logs()
    return jsonify(logs)

@app.route("/api/stats", methods=["GET"])
def audit_stats():
    stats = get_stats()
    return jsonify(stats)

@app.route("/api/agents", methods=["GET"])
def list_agents():
    return jsonify(get_agents())

@app.route("/api/policies", methods=["GET"])
def get_policies():
    """Returns current role permissions and available tools."""
    policies = gateway.policy_engine.get_policies()
    available_tools = ["read_file", "write_file", "list_files", "web_search"]
    roles = policies.get("roles", {})
    matrix = {}
    for role, cfg in roles.items():
        allowed = cfg.get("allowed_tools", [])
        matrix[role] = {}
        for tool in available_tools:
            matrix[role][tool] = ("*" in allowed) or (tool in allowed)

    return jsonify({
        "status": "success",
        "roles": list(roles.keys()),
        "tools": available_tools,
        "matrix": matrix,
        "policies": policies
    })

@app.route("/api/policies/update", methods=["POST"])
def update_policy():
    """Updates role permissions, logs changes in audit log, and persists to rules.json."""
    data = request.get_json() or {}
    role = data.get("role")
    tool = data.get("tool")
    allow = data.get("allow")
    actor = data.get("actor", "Admin (Demo Mode)")

    if not role or not tool or allow is None:
        return jsonify({"status": "error", "message": "Missing role, tool, or allow parameter"}), 400

    try:
        diff = gateway.policy_engine.update_role_tool_permission(role, tool, bool(allow), actor=actor)
        if diff:
            # Record policy modification in audit logs
            reason = f"POLICY MODIFIED: Role '{role}' permission for tool '{tool}' changed from {diff['old_status']} to {diff['new_status']} by {actor}."
            log_audit(
                agent_id=actor,
                agent_role="admin",
                tool_name=f"policy_update:{tool}",
                arguments={"role": role, "tool": tool, "allow": allow},
                decision="POLICY_CHANGE",
                reason=reason,
                output=f"Updated: {role} -> {tool} = {diff['new_status']}"
            )
            return jsonify({
                "status": "success",
                "message": reason,
                "diff": diff
            })
        else:
            return jsonify({
                "status": "success",
                "message": f"No change: Role '{role}' already has permission '{'ALLOW' if allow else 'DENY'}' for tool '{tool}'."
            })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/policies/batch-update", methods=["POST"])
def batch_update_policies():
    """Updates multiple role-tool permissions in one call and records an audit log."""
    data = request.get_json() or {}
    changes = data.get("changes", [])  # List of {"role": "analyst", "tool": "write_file", "allow": true}
    actor = data.get("actor", "Admin (Demo Mode)")

    diffs = []
    try:
        for c in changes:
            role = c.get("role")
            tool = c.get("tool")
            allow = c.get("allow")
            diff = gateway.policy_engine.update_role_tool_permission(role, tool, bool(allow), actor=actor)
            if diff:
                diffs.append(diff)

        if diffs:
            summary_reasons = [f"{d['role']}.{d['tool']}: {d['old_status']}->{d['new_status']}" for d in diffs]
            log_audit(
                agent_id=actor,
                agent_role="admin",
                tool_name="policy_batch_update",
                arguments={"count": len(diffs), "changes": diffs},
                decision="POLICY_CHANGE",
                reason=f"POLICY APPLIED: {', '.join(summary_reasons)} (by {actor}).",
                output=f"{len(diffs)} permission(s) successfully updated."
            )

        return jsonify({
            "status": "success",
            "message": f"Successfully updated {len(diffs)} permission(s)." if diffs else "No changes detected.",
            "diffs": diffs
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/policies/reset", methods=["POST"])
def reset_policy():
    """Resets policies to factory default configuration and logs audit entry."""
    data = request.get_json() or {}
    actor = data.get("actor", "Admin (Demo Mode)")
    success = gateway.policy_engine.reset_policies(actor=actor)
    if success:
        log_audit(
            agent_id=actor,
            agent_role="admin",
            tool_name="policy_reset",
            arguments={},
            decision="POLICY_CHANGE",
            reason=f"POLICY RESET: All role-to-tool permissions restored to factory defaults by {actor}.",
            output="Restored default policies from default_rules.json."
        )
        return jsonify({"status": "success", "message": "All policies have been reset to default configuration."})
    return jsonify({"status": "error", "message": "Default rules configuration file not found."}), 500

if __name__ == "__main__":
    print("=" * 60)
    print(" MCP Guard: Secure Tool Access Gateway Prototype")
    print(f" Local Sandbox Root: {SANDBOX_DIR}")
    print(" Dashboard running at: http://127.0.0.1:5000")
    print("=" * 60)
    app.run(host="127.0.0.1", port=5000, debug=True)
