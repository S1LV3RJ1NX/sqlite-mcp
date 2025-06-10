import argparse

from mcp.server.fastmcp import FastMCP

from src.logger import logger
from src.tools import discover_tools


def run_streaming_server(args):
    """
    Initialize and run the streaming MCP server with discovered tools.

    Args:
        args (argparse.Namespace): Command line arguments containing:
            - transport: Transport protocol to use (default: 'streamable-http')
            - host: Server host address (default: '0.0.0.0')
            - port: Server port number (default: 8001)
    """
    # Auto-discover streaming tools from the tools folder
    logger.info("🔍 Discovering streaming MCP tools...")
    discovered_tools = discover_tools()

    # Initialize FastMCP server with streaming configuration
    mcp = FastMCP(
        name="streaming-mcp-server",
        version="1.0.0",
        description="A stateless streaming MCP server for real-time data processing",
        host=args.host,
        port=args.port,
        stateless_http=True,  # Enable stateless mode
    )

    # Register all discovered tools with the server
    logger.info("📝 Registering streaming tools with FastMCP...")
    for tool_info in discovered_tools:
        mcp.add_tool(
            fn=tool_info["function"],  # The actual tool function
            name=tool_info["name"],  # Tool identifier
            description=tool_info["description"],  # Tool documentation
        )

        logger.info(f"Registered tool: {tool_info['name']}")

    # Start the server with the specified transport protocol
    logger.info(f"🚀 Starting streaming server with {len(discovered_tools)} tools")
    logger.info(f"📡 Transport: {args.transport}")
    logger.info(f"🌐 URL: http://{args.host}:{args.port}/mcp")

    mcp.run(transport=args.transport)


if __name__ == "__main__":
    # Configure command line argument parser
    parser = argparse.ArgumentParser(
        description="Run the streaming MCP server with configurable options"
    )
    parser.add_argument(
        "--transport",
        type=str,
        default="streamable-http",
        help="Transport protocol to use (default: streamable-http)",
    )
    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Server host address (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port", type=int, default=8001, help="Server port number (default: 8001)"
    )
    args = parser.parse_args()
    run_streaming_server(args)
