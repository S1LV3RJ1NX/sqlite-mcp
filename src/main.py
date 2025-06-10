# https://cloud.google.com/blog/topics/developers-practitioners/use-google-adk-and-mcp-with-an-external-server
import argparse
import contextlib
from collections.abc import AsyncIterator

import mcp.types as types
import uvicorn
from mcp.server.lowlevel import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.types import Receive, Scope, Send

from src.config import settings
from src.logger import logger
from src.tools import discover_tools

# Create the low-level MCP server
mcp_server = Server("sqlite-db-mcp-server")


@mcp_server.list_tools()
async def list_tools() -> list[types.Tool]:
    """List all available database tools."""
    tools_list = discover_tools()
    mcp_tools = []

    for tool_info in tools_list:
        tool_name = tool_info["name"]
        tool_function = tool_info["function"]
        tool_description = tool_info["description"]

        # Create input schema based on function signature
        input_schema = create_input_schema_for_function(tool_function)

        mcp_tools.append(
            types.Tool(
                name=tool_name,
                description=tool_description or f"Execute {tool_name} tool",
                inputSchema=input_schema,
            )
        )
        logger.info(f"✅ Registered tool: {tool_name}")

    return mcp_tools


@mcp_server.call_tool()
async def call_tool(
    name: str, arguments: dict
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    """Execute a database tool by name with given arguments."""
    tools_list = discover_tools()

    # Find the tool by name
    tool_function = None
    for tool_info in tools_list:
        if tool_info["name"] == name:
            tool_function = tool_info["function"]
            break

    if not tool_function:
        return [
            types.TextContent(
                type="text",
                text=f"Tool '{name}' not found",
            )
        ]

    try:
        # Call the tool function with the provided arguments
        result = await tool_function(**arguments)

        # Convert result to TextContent
        if isinstance(result, dict):
            import json

            result_text = json.dumps(result, indent=2)
        elif isinstance(result, list):
            import json

            result_text = json.dumps(result, indent=2)
        else:
            result_text = str(result)

        return [
            types.TextContent(
                type="text",
                text=result_text,
            )
        ]

    except Exception as e:
        logger.error(f"Error executing tool '{name}': {e}", exc_info=True)
        return [
            types.TextContent(
                type="text",
                text=f"Error executing tool '{name}': {str(e)}",
            )
        ]


def create_input_schema_for_function(func) -> dict:
    """Create JSON schema for function parameters."""
    import inspect

    sig = inspect.signature(func)
    properties = {}
    required = []

    for param_name, param in sig.parameters.items():
        param_type = "string"  # Default to string

        # Try to infer type from annotation
        if param.annotation != inspect.Parameter.empty:
            if param.annotation == str:
                param_type = "string"
            elif param.annotation == int:
                param_type = "integer"
            elif param.annotation == float:
                param_type = "number"
            elif param.annotation == bool:
                param_type = "boolean"

        properties[param_name] = {
            "type": param_type,
            "description": f"Parameter {param_name}",
        }

        # Add to required if no default value
        if param.default == inspect.Parameter.empty:
            required.append(param_name)

    return {
        "type": "object",
        "properties": properties,
        "required": required,
    }


# Create session manager
session_manager = StreamableHTTPSessionManager(
    app=mcp_server,
    event_store=None,
    stateless=True,
)


async def handle_streamable_http(scope: Scope, receive: Receive, send: Send) -> None:
    """Handle MCP requests through StreamableHTTP."""
    await session_manager.handle_request(scope, receive, send)


@contextlib.asynccontextmanager
async def lifespan(app: Starlette) -> AsyncIterator[None]:
    """Context manager for session manager."""
    async with session_manager.run():
        logger.info("🚀 SQLite DB MCP Server started with StreamableHTTP!")
        logger.info("🔍 Discovering and registering database tools...")

        # Log discovered tools
        tools_list = discover_tools()
        logger.info(
            f"📋 Discovered {len(tools_list)} tools: {[tool['name'] for tool in tools_list]}"
        )

        try:
            yield
        finally:
            logger.info("👋 SQLite DB MCP Server shutting down...")


def create_app() -> Starlette:
    """Create the Starlette application."""
    from starlette.requests import Request
    from starlette.responses import JSONResponse
    from starlette.routing import Route

    async def handle_root(request: Request):
        """Simple health check endpoint."""
        return JSONResponse(
            {
                "status": "ok",
                "message": "SQLite DB MCP Server is running",
                "mcp_endpoint": "/mcp",
            }
        )

    app = Starlette(
        debug=True,
        routes=[
            Route("/", endpoint=handle_root, methods=["GET"]),
            Mount("/mcp", app=handle_streamable_http),
        ],
        lifespan=lifespan,
    )

    return app


def run_server(args):
    """Run the MCP server using uvicorn with Starlette."""
    logger.info("🚀 Starting SQLite DB MCP Server...")
    logger.info(f"🌐 Server will be available at: http://{args.host}:{args.port}")
    logger.info(f"📡 MCP endpoint: http://{args.host}:{args.port}/mcp")
    logger.info(f"🏥 Health check: http://{args.host}:{args.port}/")

    app = create_app()
    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_level=settings.LOG_LEVEL.lower(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the SQLite DB MCP server")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Server host")
    parser.add_argument("--port", type=int, default=8001, help="Server port")

    args = parser.parse_args()

    try:
        run_server(args)
    except KeyboardInterrupt:
        logger.info("\n⏹️  MCP Server stopped by user.")
    except Exception as e:
        logger.critical(f"💥 Server error: {e}", exc_info=True)
    finally:
        logger.info("�� Server exiting.")
