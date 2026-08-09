import aiosqlite
from pathlib import Path
from typing import Any, Dict, Optional


# База данных будет лежать рядом с этим файлом.
DB_PATH = str(Path(__file__).resolve().parent / "pickme.sqlite3")


async def init_db() -> None:
    """
    Создаёт таблицу задач, если её ещё нет.
    Вызывай эту функцию при запуске бота.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        # WAL-режим полезен для SQLite: меньше блокировок при асинхронной работе.
        await db.execute("PRAGMA journal_mode=WAL;")

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                done INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )

        # Индекс, чтобы быстрее искать задачи конкретного пользователя.
        await db.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_tasks_user_id
            ON tasks(user_id)
            """
        )

        await db.commit()


async def add_task(user_id: int, text: str) -> int:
    """
    Добавить задачу пользователю.
    Возвращает ID новой задачи.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            INSERT INTO tasks (user_id, text, done)
            VALUES (?, ?, 0)
            """,
            (user_id, text.strip()),
        )

        await db.commit()

        task_id = cursor.lastrowid
        return int(task_id) if task_id is not None else 0


async def get_task(user_id: int, task_id: int) -> Optional[Dict[str, Any]]:
    """
    Получить одну задачу пользователя по ID.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        cursor = await db.execute(
            """
            SELECT id, text, done
            FROM tasks
            WHERE id = ? AND user_id = ?
            """,
            (task_id, user_id),
        )

        row = await cursor.fetchone()

        if row is None:
            return None

        return {
            "id": row["id"],
            "text": row["text"],
            "done": bool(row["done"]),
        }


async def get_tasks(user_id: int) -> Dict[int, Dict[str, Any]]:
    """
    Получить все задачи пользователя.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        cursor = await db.execute(
            """
            SELECT id, text, done
            FROM tasks
            WHERE user_id = ?
            ORDER BY id ASC
            """,
            (user_id,),
        )

        rows = await cursor.fetchall()

        tasks: Dict[int, Dict[str, Any]] = {}

        for row in rows:
            tasks[row["id"]] = {
                "text": row["text"],
                "done": bool(row["done"]),
            }

        return tasks


async def mark_task_done(user_id: int, task_id: int) -> Optional[Dict[str, Any]]:
    """
    Отметить задачу выполненной.
    Возвращает обновлённую задачу или None, если задача не найдена.
    """
    task = await get_task(user_id, task_id)

    if task is None:
        return None

    task["done"] = True

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            UPDATE tasks
            SET done = 1
            WHERE id = ? AND user_id = ?
            """,
            (task_id, user_id),
        )

        await db.commit()

    return task


async def delete_task(user_id: int, task_id: int) -> bool:
    """
    Удалить задачу.
    Возвращает True, если задача была удалена.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            DELETE FROM tasks
            WHERE id = ? AND user_id = ?
            """,
            (task_id, user_id),
        )

        await db.commit()

        return cursor.rowcount > 0