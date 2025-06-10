import argparse

import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from src.config import settings
from src.logger import logger
from src.tools import discover_tools


def create_mcp_server() -> FastMCP:
    """
    Create and configure the FastMCP server with discovered tools.

    Returns:
        FastMCP: Configured FastMCP server instance
    """
    # Auto-discover tools from the tools folder
    logger.info("🔍 Discovering MCP tools...")
    tools_list = discover_tools()
    logger.info(
        f"Discovered {len(tools_list)} tools: {[tool['name'] for tool in tools_list]}"
    )

    # Create FastMCP server
    mcp = FastMCP("sqlite-db-mcp-server")

    # Register discovered tools with the server
    for tool_info in tools_list:
        tool_name = tool_info["name"]
        tool_function = tool_info["function"]
        tool_description = tool_info["description"]

        # Add tool to FastMCP server directly using the function
        mcp.add_tool(
            fn=tool_function,
            name=tool_name,
            description=tool_description or f"Execute {tool_name} tool",
        )
        logger.info(f"✅ Registered tool: {tool_name}")

    return mcp


def create_app() -> Starlette:
    """Create the Starlette application with FastMCP integration."""
    mcp = create_mcp_server()

    async def handle_root(request: Request):
        """Simple health check endpoint."""
        return JSONResponse(
            {"status": "ok", "message": "SQLite DB MCP Server is running"}
        )

    # Create Starlette application with FastMCP mounted at /mcp
    app = Starlette(
        routes=[
            Route("/", endpoint=handle_root, methods=["GET"]),
            Mount("/mcp", app=mcp),  # Mount FastMCP at /mcp path
        ],
    )

    logger.info("🌟 Starlette application created with FastMCP mounted at /mcp")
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
