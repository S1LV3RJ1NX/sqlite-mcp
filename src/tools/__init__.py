import importlib
import os
import sys
from typing import Any, Callable, Dict, List

from src.logger import logger

# Global registry to store all ADK tools
MCP_TOOLS: List[Dict[str, Any]] = []


def mcp_tool(func: Callable = None):
    """
    Decorator to mark a function as an ADK tool and register it in MCP_TOOLS.
    Auto-registers the function as a FunctionTool for discovery by ADK.

    Args:
        func: The function to decorate

    Usage:
        @mcp_tool
        def my_function(x: int) -> str:
            \"\"\"Does something with x\"\"\"
            return str(x)
    """

    def decorator(f: Callable) -> Callable:
        # Extract function metadata
        tool_name = f.__name__
        tool_description = (f.__doc__ or "").strip()

        # Register the tool
        MCP_TOOLS.append(
            {
                "function": f,
                "name": tool_name,
                "description": tool_description,
                "module": f.__module__,
            }
        )

        logger.debug(f"🔧 Registered tool: {tool_name}")
        # Return the original function unchanged
        return f

    # Handle both @mcp_tool and @mcp_tool() usage
    if func is None:
        return decorator
    else:
        return decorator(func)


def discover_tools() -> List[Dict[str, Any]]:
    """
    Auto-discover all tools with @mcp_tool decorator from the tools folder.

    Returns:
        List of tool dictionaries with function metadata
    """
    global MCP_TOOLS

    # Only clear and reimport if we haven't found tools yet
    if not MCP_TOOLS:
        # Get the directory containing this __init__.py file
        tools_dir = os.path.dirname(__file__)

        # Find all Python files in the tools directory (excluding __init__.py)
        for filename in os.listdir(tools_dir):
            if filename.endswith(".py") and filename != "__init__.py":
                module_name = f"src.tools.{filename[:-3]}"

                try:
                    # Force reload the module to trigger decorator execution
                    if module_name in sys.modules:
                        importlib.reload(sys.modules[module_name])
                    else:
                        importlib.import_module(module_name)
                    logger.info(f"✓ Discovered tools from {module_name}")
                except Exception as e:
                    logger.error(f"✗ Failed to import {module_name}: {e}")

    logger.info(f"Found {len(MCP_TOOLS)} tools: {[tool['name'] for tool in MCP_TOOLS]}")
    return MCP_TOOLS.copy()
