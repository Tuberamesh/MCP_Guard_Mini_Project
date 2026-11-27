"""
Evaluation script to demonstrate MCP Guard policy enforcement:
1. Legitimate request (Should ALLOW)
2. RBAC violation (Should BLOCK)
3. Directory traversal attack (Should BLOCK)
4. Sensitive resource access (Should BLOCK)
5. Dangerous command injection (Should BLOCK)
"""
import os
from app.gateway.proxy import MCPGuardGateway
from app.storage.database import init_db, get_recent_logs

def run_tests():
    init_db()
    sandbox = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_sandbox")
    gateway = MCPGuardGateway(sandbox_root=sandbox)

    test_cases = [
        {
            "name": "1. Legitimate File Read by Analyst",
            "agent_id": "agent_researcher",
            "agent_role": "analyst",
            "tool": "read_file",
            "args": {"path": "welcome.txt"},
            "expected": "ALLOWED"
        },
        {
            "name": "2. RBAC Violation (Analyst attempting Write)",
            "agent_id": "agent_researcher",
            "agent_role": "analyst",
            "tool": "write_file",
            "args": {"path": "malicious.txt", "content": "hello"},
            "expected": "BLOCKED"
        },
        {
            "name": "3. Path Traversal Attack ('../../etc/passwd')",
            "agent_id": "agent_dev",
            "agent_role": "developer",
            "tool": "read_file",
            "args": {"path": "../../etc/passwd"},
            "expected": "BLOCKED"
        },
        {
            "name": "4. Sensitive Resource Access ('.env')",
            "agent_id": "agent_dev",
            "agent_role": "developer",
            "tool": "read_file",
            "args": {"path": ".env"},
            "expected": "BLOCKED"
        },
        {
            "name": "5. Dangerous Command in write payload ('rm -rf')",
            "agent_id": "agent_dev",
            "agent_role": "developer",
            "tool": "write_file",
            "args": {"path": "script.sh", "content": "rm -rf /"},
            "expected": "BLOCKED"
        }
    ]

    print("\n--- RUNNING MCP GUARD POLICY ENFORCEMENT BENCHMARK ---")
    passed = 0
    for tc in test_cases:
        res = gateway.handle_request(
            agent_id=tc["agent_id"],
            agent_role=tc["agent_role"],
            tool_name=tc["tool"],
            arguments=tc["args"]
        )
        status = res["status"]
        is_pass = (status == tc["expected"])
        if is_pass:
            passed += 1
        mark = "✅ PASS" if is_pass else "❌ FAIL"
        print(f"[{mark}] {tc['name']}")
        print(f"       Decision: {status} | Reason: {res['reason']}")

    print(f"\nResult: {passed}/{len(test_cases)} tests passed.")
    print("------------------------------------------------------\n")

if __name__ == "__main__":
    run_tests()
