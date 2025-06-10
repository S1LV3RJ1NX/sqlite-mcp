# Run this file to create the database only once
import asyncio
import os

import aiosqlite

from src.config import settings
from src.logger import logger


async def create_database():
    # Check if the database already exists
    db_exists = os.path.exists(settings.DATABASE_PATH)

    conn = await aiosqlite.connect(settings.DATABASE_PATH)
    cursor = await conn.cursor()

    if not db_exists:
        logger.info(f"Creating new database at {settings.DATABASE_PATH}...")
        # Create users table
        await cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT NOT NULL
            )
        """
        )
        logger.info("Created 'users' table.")

        # Create todos table
        await cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                task TEXT NOT NULL,
                completed BOOLEAN NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """
        )
        logger.info("Created 'todos' table.")

        # Insert dummy users
        dummy_users = [
            ("alice", "alice@example.com"),
            ("bob", "bob@example.com"),
            ("charlie", "charlie@example.com"),
            ("dan", "dan@example.com"),
            ("eve", "eve@example.com"),
            ("frank", "frank@example.com"),
            ("grace", "grace@example.com"),
            ("hank", "hank@example.com"),
            ("irene", "irene@example.com"),
            ("jack", "jack@example.com"),
        ]
        await cursor.executemany(
            "INSERT INTO users (username, email) VALUES (?, ?)", dummy_users
        )
        logger.info(f"Inserted {len(dummy_users)} dummy users.")

        # Insert dummy todos
        dummy_todos = [
            (1, "Buy groceries", 0),
            (1, "Read a book", 1),
            (2, "Finish project report", 0),
            (2, "Go for a run", 0),
            (3, "Plan weekend trip", 1),
            (3, "Buy plane tickets", 0),
            (4, "Buy groceries", 0),
            (4, "Read a book", 1),
            (5, "Finish project report", 0),
            (5, "Go for a run", 0),
            (6, "Plan weekend trip", 1),
        ]
        await cursor.executemany(
            "INSERT INTO todos (user_id, task, completed) VALUES (?, ?, ?)", dummy_todos
        )
        logger.info(f"Inserted {len(dummy_todos)} dummy todos.")

        await conn.commit()
        logger.info("Database created and populated successfully.")
    else:
        logger.info(
            f"Database already exists at {settings.DATABASE_PATH}. No changes made."
        )

    await conn.close()


if __name__ == "__main__":
    asyncio.run(create_database())
