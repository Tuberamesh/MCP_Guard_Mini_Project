import os

class MockMCPServer:
    """Simulates an MCP server exposing file operations and queries."""
    def __init__(self, sandbox_root: str):
        self.sandbox_root = os.path.abspath(sandbox_root)
        os.makedirs(self.sandbox_root, exist_ok=True)

    def _resolve(self, relative_path: str):
        return os.path.abspath(os.path.join(self.sandbox_root, relative_path))

    def read_file(self, path: str):
        full_path = self._resolve(path)
        if not os.path.exists(full_path):
            return {"status": "error", "message": f"File '{path}' does not exist"}
        with open(full_path, "r") as f:
            return {"status": "success", "content": f.read()}

    def write_file(self, path: str, content: str):
        full_path = self._resolve(path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w") as f:
            f.write(content)
        return {"status": "success", "message": f"File '{path}' written successfully ({len(content)} bytes)"}

    def list_files(self, path: str = "."):
        full_path = self._resolve(path)
        if not os.path.exists(full_path):
            return {"status": "error", "message": f"Path '{path}' not found"}
        entries = os.listdir(full_path)
        return {"status": "success", "files": entries}

    def web_search(self, query: str):
        return {
            "status": "success",
            "results": [
                {"title": f"Result for {query}", "snippet": f"Simulated safe response for search query: '{query}'"}
            ]
        }

    def execute_tool(self, tool_name: str, arguments: dict):
        if hasattr(self, tool_name):
            method = getattr(self, tool_name)
            try:
                return method(**arguments)
            except TypeError as e:
                return {"status": "error", "message": f"Invalid arguments for {tool_name}: {str(e)}"}
        return {"status": "error", "message": f"Tool '{tool_name}' not implemented on MCP server"}
