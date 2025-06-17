import re
import time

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


@mcp_tool
async def validate_sql_query(sql_query: str) -> dict:
    """Validates a SQL query for safety and correctness without executing it.

    Args:
        sql_query: The SQL query to validate

    Returns:
        dict: Validation results with safety assessment and suggestions
    """
    try:
        if not sql_query or not isinstance(sql_query, str):
            raise McpError(
                ErrorData(
                    code=INVALID_PARAMS, message="sql_query must be a non-empty string"
                )
            )

        # Convert to lowercase for analysis
        query_lower = sql_query.lower().strip()

        # Check for unsafe operations
        unsafe_keywords = [
            "insert",
            "update",
            "delete",
            "drop",
            "alter",
            "create",
            "truncate",
            "replace",
            "merge",
            "grant",
            "revoke",
            "exec",
            "execute",
            "sp_",
            "xp_",
        ]

        safety_issues = []
        for keyword in unsafe_keywords:
            if re.search(rf"\b{keyword}\b", query_lower):
                safety_issues.append(f"Contains unsafe keyword: {keyword}")

        # Check if it's a valid SELECT statement
        is_select = query_lower.startswith("select")

        # Basic syntax validation
        syntax_issues = []
        if not is_select and not safety_issues:
            syntax_issues.append("Query must be a SELECT statement")

        # Check for balanced parentheses
        if sql_query.count("(") != sql_query.count(")"):
            syntax_issues.append("Unbalanced parentheses")

        # Check for potential SQL injection patterns
        injection_patterns = [
            r";\s*--",
            r";\s*/\*",
            r"'\s*or\s*'",
            r"'\s*union\s*",
            r"'\s*and\s*'",
            r"--\s*$",
            r"/\*.*\*/",
        ]

        injection_issues = []
        for pattern in injection_patterns:
            if re.search(pattern, query_lower):
                injection_issues.append(f"Potential SQL injection pattern detected")
                break

        # Overall assessment
        is_safe = len(safety_issues) == 0 and len(injection_issues) == 0
        is_valid = len(syntax_issues) == 0

        return {
            "is_safe": is_safe,
            "is_valid": is_valid,
            "is_select_query": is_select,
            "safety_issues": safety_issues,
            "syntax_issues": syntax_issues,
            "injection_issues": injection_issues,
            "query_type": "SELECT" if is_select else "OTHER",
            "recommendation": "APPROVE" if is_safe and is_valid else "REJECT",
        }

    except McpError:
        raise  # Re-raise MCP errors as-is
    except Exception as e:
        raise McpError(
            ErrorData(
                code=INTERNAL_ERROR,
                message=f"An unexpected error occurred while validating query: {str(e)}",
            )
        ) from e


@mcp_tool
async def execute_safe_query(sql_query: str, max_rows: int = 1000) -> dict:
    """Executes a SQL query with safety checks and result limiting.

    Args:
        sql_query: The SQL query to execute (must be a safe SELECT statement)
        max_rows: Maximum number of rows to return (default: 1000)

    Returns:
        dict: Execution results with data, metadata, and performance info
    """
    try:
        if not sql_query or not isinstance(sql_query, str):
            raise McpError(
                ErrorData(
                    code=INVALID_PARAMS, message="sql_query must be a non-empty string"
                )
            )

        # First validate the query
        validation = await validate_sql_query(sql_query)
        if not validation["is_safe"] or not validation["is_valid"]:
            return {
                "success": False,
                "error": "Query failed validation",
                "validation_issues": validation,
                "data": [],
            }

        # Execute the query with timing
        start_time = time.time()
        conn = await get_db_connection()
        cursor = await conn.cursor()

        # Add LIMIT clause if not present and max_rows is specified
        if max_rows > 0 and "limit" not in sql_query.lower():
            sql_query += f" LIMIT {max_rows}"

        await cursor.execute(sql_query)
        rows = await cursor.fetchall()

        # Get column names
        column_names = (
            [description[0] for description in cursor.description]
            if cursor.description
            else []
        )

        await conn.close()
        execution_time = (time.time() - start_time) * 1000  # Convert to milliseconds

        # Convert rows to dictionaries
        results = [dict(row) for row in rows]

        return {
            "success": True,
            "query_executed": sql_query,
            "row_count": len(results),
            "data": results,
            "columns": column_names,
            "execution_time_ms": round(execution_time, 2),
            "was_limited": len(results) == max_rows,
            "max_rows": max_rows,
        }

    except aiosqlite.Error as e:
        return {
            "success": False,
            "error": f"Database error: {str(e)}",
            "query_executed": sql_query,
            "data": [],
        }
    except McpError:
        raise  # Re-raise MCP errors as-is
    except Exception as e:
        return {
            "success": False,
            "error": f"Unexpected error: {str(e)}",
            "query_executed": sql_query,
            "data": [],
        }
