from flask import Blueprint, jsonify

# Compatibility stub for frontend MCP store.
# MCP is intentionally disabled in this backend build, but we still expose
# these routes so the UI does not spam 404s in normal usage.
mcp_bp = Blueprint("mcp", __name__)


@mcp_bp.get("/mcp/tools")
def list_tools():
    return jsonify(
        {
            "success": True,
            "tools": [],
            "message": "MCP tools are currently disabled on this server.",
        }
    )


@mcp_bp.post("/mcp/tools")
def add_tool():
    return jsonify(
        {
            "success": False,
            "error": "MCP tools are currently disabled on this server.",
        }
    )


@mcp_bp.put("/mcp/tools/<tool_name>")
def update_tool(tool_name: str):
    return jsonify(
        {
            "success": False,
            "error": f"MCP tool '{tool_name}' cannot be updated because MCP is disabled.",
        }
    )


@mcp_bp.delete("/mcp/tools/<tool_name>")
def delete_tool(tool_name: str):
    return jsonify(
        {
            "success": False,
            "error": f"MCP tool '{tool_name}' cannot be removed because MCP is disabled.",
        }
    )


@mcp_bp.post("/mcp/tools/<tool_name>/execute")
def execute_tool(tool_name: str):
    return jsonify(
        {
            "success": False,
            "error": f"MCP tool '{tool_name}' cannot be executed because MCP is disabled.",
        }
    )


@mcp_bp.get("/mcp/executions")
def list_executions():
    return jsonify(
        {
            "success": True,
            "executions": [],
            "message": "No executions available while MCP is disabled.",
        }
    )

