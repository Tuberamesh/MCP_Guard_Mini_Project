from app.policies.evaluator import PolicyEngine
from app.sandbox.executor import MockMCPServer
from app.storage.database import log_audit

class MCPGuardGateway:
    def __init__(self, sandbox_root: str):
        self.policy_engine = PolicyEngine(sandbox_root)
        self.mcp_server = MockMCPServer(sandbox_root)

    def handle_request(self, agent_id: str, agent_role: str, tool_name: str, arguments: dict):
        # Step 1: Intercept & Evaluate against security policies
        decision = self.policy_engine.evaluate(agent_id, agent_role, tool_name, arguments)

        if not decision.allowed:
            # Block unauthorized request and log audit trail
            log_audit(
                agent_id=agent_id,
                agent_role=agent_role,
                tool_name=tool_name,
                arguments=arguments,
                decision="BLOCKED",
                reason=decision.reason,
                output=None
            )
            return {
                "allowed": False,
                "status": "BLOCKED",
                "reason": decision.reason,
                "execution_output": None
            }

        # Step 2: Forward authorized request to MCP Server
        execution_output = self.mcp_server.execute_tool(tool_name, arguments)

        # Step 3: Record audit log for legitimate execution
        log_audit(
            agent_id=agent_id,
            agent_role=agent_role,
            tool_name=tool_name,
            arguments=arguments,
            decision="ALLOWED",
            reason=decision.reason,
            output=execution_output
        )

        return {
            "allowed": True,
            "status": "ALLOWED",
            "reason": decision.reason,
            "execution_output": execution_output
        }
