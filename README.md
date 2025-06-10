# MCP Server for SQLite DB with ADK

This is a simple MCP server for SQLite DB with ADK.

## Setup

- Install uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

- Install dependencies

```bash
uv sync
```

## Setup DB (only once)

```bash
python -m src.create_db
```

## Run

```bash
python -m src.main --host 127.0.0.1 --port 8001
```
