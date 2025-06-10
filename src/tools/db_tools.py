import aiosqlite
from mcp.shared.exceptions import McpError
from mcp.types import INTERNAL_ERROR, INVALID_PARAMS, ErrorData

from src.config import settings
from src.tools import mcp_tool


async def get_db_connection():
    conn = await aiosqlite.connect(settings.DATABASE_PATH)
    conn.row_factory = aiosqlite.Row  # To access columns by name
    return conn


@mcp_tool
async def list_db_tables(dummy_param: str) -> dict:
    """Lists all tables in the SQLite database.

    Args:
        dummy_param (str): This parameter is not used by the function
                           but helps ensure schema generation. A non-empty string is expected.
    Returns:
        dict: A dictionary with keys 'success' (bool), 'message' (str),
              and 'tables' (list[str]) containing the table names if successful.
    """
    try:
        if not dummy_param or not isinstance(dummy_param, str):
            raise McpError(
                ErrorData(
                    code=INVALID_PARAMS,
                    message="dummy_param must be a non-empty string",
                )
            )

        conn = await get_db_connection()
        cursor = await conn.cursor()
        await cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        rows = await cursor.fetchall()
        tables = [row[0] for row in rows]
        await conn.close()
        return {
            "success": True,
            "message": "Tables listed successfully.",
            "tables": tables,
        }
    except aiosqlite.Error as e:
        raise McpError(
            ErrorData(
                code=INTERNAL_ERROR,
                message=f"Database error while listing tables: {str(e)}",
            )
        ) from e
    except McpError:
        raise  # Re-raise MCP errors as-is
    except Exception as e:
        raise McpError(
            ErrorData(
                code=INTERNAL_ERROR,
                message=f"An unexpected error occurred while listing tables: {str(e)}",
            )
        ) from e


@mcp_tool
async def get_table_schema(table_name: str) -> dict:
    """Gets the schema (column names and types) of a specific table.

    Args:
        table_name: The name of the table to get schema for

    Returns:
        dict: A dictionary containing table name and column information
    """
    try:
        if not table_name or not isinstance(table_name, str):
            raise McpError(
                ErrorData(
                    code=INVALID_PARAMS, message="table_name must be a non-empty string"
                )
            )

        conn = await get_db_connection()
        cursor = await conn.cursor()
        await cursor.execute(f"PRAGMA table_info('{table_name}');")
        schema_info = await cursor.fetchall()
        await conn.close()

        if not schema_info:
            raise McpError(
                ErrorData(
                    code=INVALID_PARAMS,
                    message=f"Table '{table_name}' not found or no schema information available",
                )
            )

        columns = [{"name": row["name"], "type": row["type"]} for row in schema_info]
        return {"table_name": table_name, "columns": columns}

    except aiosqlite.Error as e:
        raise McpError(
            ErrorData(
                code=INTERNAL_ERROR,
                message=f"Database error while getting schema for table '{table_name}': {str(e)}",
            )
        ) from e
    except McpError:
        raise  # Re-raise MCP errors as-is
    except Exception as e:
        raise McpError(
            ErrorData(
                code=INTERNAL_ERROR,
                message=f"An unexpected error occurred while getting table schema: {str(e)}",
            )
        ) from e


@mcp_tool
async def query_db_table(table_name: str, columns: str, condition: str) -> list[dict]:
    """Queries a table with an optional condition.

    Args:
        table_name: The name of the table to query.
        columns: Comma-separated list of columns to retrieve (e.g., "id, name"). Use "*" for all columns.
        condition: Optional SQL WHERE clause condition (e.g., "id = 1" or "completed = 0"). Use empty string for no condition.
    Returns:
        A list of dictionaries, where each dictionary represents a row.
    """
    try:
        if not table_name or not isinstance(table_name, str):
            raise McpError(
                ErrorData(
                    code=INVALID_PARAMS, message="table_name must be a non-empty string"
                )
            )

        if not columns or not isinstance(columns, str):
            raise McpError(
                ErrorData(
                    code=INVALID_PARAMS,
                    message="columns must be a non-empty string (use '*' for all columns)",
                )
            )

        conn = await get_db_connection()
        cursor = await conn.cursor()
        query = f"SELECT {columns} FROM {table_name}"
        if condition and condition.strip():
            query += f" WHERE {condition}"
        query += ";"

        await cursor.execute(query)
        rows = await cursor.fetchall()
        results = [dict(row) for row in rows]
        await conn.close()
        return results

    except aiosqlite.Error as e:
        raise McpError(
            ErrorData(
                code=INTERNAL_ERROR,
                message=f"Database error while querying table '{table_name}': {str(e)}",
            )
        ) from e
    except McpError:
        raise  # Re-raise MCP errors as-is
    except Exception as e:
        raise McpError(
            ErrorData(
                code=INTERNAL_ERROR,
                message=f"An unexpected error occurred while querying table: {str(e)}",
            )
        ) from e
