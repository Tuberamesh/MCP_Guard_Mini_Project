import os
import json
import shutil
from pathlib import Path

POLICY_FILE = os.path.join(os.path.dirname(__file__), "rules.json")
DEFAULT_POLICY_FILE = os.path.join(os.path.dirname(__file__), "default_rules.json")

class PolicyDecision:
    def __init__(self, allowed: bool, reason: str):
        self.allowed = allowed
        self.reason = reason

class PolicyEngine:
    def __init__(self, sandbox_root: str):
        self.sandbox_root = os.path.abspath(sandbox_root)
        self.load_policies()

    def load_policies(self):
        with open(POLICY_FILE, "r") as f:
            self.policies = json.load(f)

    def get_policies(self):
        return self.policies

    def update_role_tool_permission(self, role: str, tool: str, allow: bool, actor: str = "Admin (Demo Mode)"):
        """
        Updates role permission for a tool, persists to rules.json, and reloads in-memory policies.
        Returns a diff dict with old_status and new_status.
        """
        if role not in self.policies.get("roles", {}):
            raise ValueError(f"Role '{role}' not found.")

        role_cfg = self.policies["roles"][role]
        allowed_tools = role_cfg.get("allowed_tools", [])
        is_currently_allowed = ("*" in allowed_tools) or (tool in allowed_tools)
        old_status = "ALLOW" if is_currently_allowed else "DENY"
        new_status = "ALLOW" if allow else "DENY"

        if old_status == new_status:
            return None  # No change

        if allow:
            if tool not in allowed_tools and "*" not in allowed_tools:
                allowed_tools.append(tool)
        else:
            if "*" in allowed_tools:
                # If wildcard was set, expand to all tools except the denied one
                all_tools = ["read_file", "write_file", "list_files", "web_search", "run_sandbox_code"]
                allowed_tools = [t for t in all_tools if t != tool]
            else:
                allowed_tools = [t for t in allowed_tools if t != tool]

        role_cfg["allowed_tools"] = allowed_tools
        self.policies["roles"][role] = role_cfg

        # Persist to rules.json
        with open(POLICY_FILE, "w") as f:
            json.dump(self.policies, f, indent=2)

        return {
            "role": role,
            "tool": tool,
            "old_status": old_status,
            "new_status": new_status,
            "actor": actor
        }

    def reset_policies(self, actor: str = "Admin (Demo Mode)"):
        """Resets policies to default_rules.json configuration."""
        if os.path.exists(DEFAULT_POLICY_FILE):
            shutil.copyfile(DEFAULT_POLICY_FILE, POLICY_FILE)
            self.load_policies()
            return True
        return False

    def evaluate(self, agent_id: str, agent_role: str, tool_name: str, arguments: dict) -> PolicyDecision:
        roles = self.policies.get("roles", {})
        
        # 1. Identity & Role Verification
        if agent_role not in roles:
            return PolicyDecision(False, f"Blocked by Identity Guard: Role '{agent_role}' is not recognized or authorized.")

        role_cfg = roles[agent_role]
        allowed_tools = role_cfg.get("allowed_tools", [])

        # 2. RBAC Check
        if "*" not in allowed_tools and tool_name not in allowed_tools:
            return PolicyDecision(False, f"Blocked by RBAC: Role '{agent_role}' is not permitted to execute tool '{tool_name}'.")

        # 3. Secure File-Path Restriction & Sandboxing
        path_arg = arguments.get("path") or arguments.get("filepath") or arguments.get("file_path")
        if path_arg:
            clean_path = str(path_arg).strip()
            # Path traversal / escape detection
            if "../" in clean_path or clean_path.startswith(".."):
                return PolicyDecision(False, "Blocked by Path Guard: Directory traversal attack detected ('..').")

            # Check for sensitive resources
            for sensitive in self.policies.get("sensitive_keywords", []):
                if sensitive.lower() in clean_path.lower():
                    return PolicyDecision(False, f"Blocked by Sensitive Resource Guard: Attempted access to protected resource '{sensitive}'.")

            # Validate path resolves within sandbox
            resolved_path = os.path.abspath(os.path.join(self.sandbox_root, clean_path))
            if not resolved_path.startswith(self.sandbox_root):
                return PolicyDecision(False, f"Blocked by Sandbox Boundary: Target path '{clean_path}' escapes the sandbox root.")

        # 4. Dangerous Command / Content Inspection
        content_arg = str(arguments.get("content", "")) + " " + str(arguments.get("command", ""))
        for dangerous in self.policies.get("dangerous_commands", []):
            if dangerous in content_arg:
                return PolicyDecision(False, f"Blocked by Tool-Argument Validation: Prohibited dangerous pattern detected: '{dangerous}'.")

        return PolicyDecision(True, "Authorized: Request meets all security policies.")
