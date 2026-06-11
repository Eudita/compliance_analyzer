# agents/shared_toolset.py
import os
import sys
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset
from mcp import StdioServerParameters

MCP_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "mcp_servers", "tools.py")
)

# Single shared instance — all agents reference this
shared_mcp_toolset = MCPToolset(
    connection_params=StdioServerParameters(
        command=sys.executable,
        args=[MCP_PATH],
        env=dict(os.environ)
    )
)