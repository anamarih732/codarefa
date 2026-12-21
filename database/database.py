"""Persistência SQLite, criação de tabelas e consultas."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from config.settings import DEFAULT_CATEGORIES


class Database:
    """Gerencia a conexão e as operações no banco de dados SQLite."""

    def __init__(self, path: Path):
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA journal_mode = WAL")
        self.connection.execute("PRAGMA synchronous = NORMAL")
        self.connection.execute("PRAGMA temp_store = MEMORY")
        self.connection.execute("PRAGMA cache_size = -8000")
        self._create_tables()
        self._seed_categories_once()

    def _create_tables(self):
        with self.connection:
            self.connection.execute(
                """CREATE TABLE IF NOT EXISTS app_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )"""
            )
            self.connection.execute(
                """CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    color TEXT NOT NULL
                )"""
            )
            self.connection.execute(
                """CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL COLLATE NOCASE UNIQUE
                )"""
            )
            project_seeded = self.connection.execute(
                "SELECT value FROM app_meta WHERE key = 'default_project_seeded'"
            ).fetchone()
            if project_seeded is None:
                project = self.connection.execute(
                    "SELECT id FROM projects ORDER BY id LIMIT 1"
                ).fetchone()
                if project is None:
                    self.connection.execute(
                        "INSERT INTO projects (name) VALUES (?)", ("Meu projeto",)
                    )
                self.connection.execute(
                    "INSERT INTO app_meta (key, value) VALUES ('default_project_seeded', '1')"
                )
            self.connection.execute(
                """CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    project_id INTEGER NOT NULL REFERENCES projects(id),
                    completed INTEGER NOT NULL DEFAULT 0,
                    urgent INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            task_columns = {
                row["name"]
                for row in self.connection.execute("PRAGMA table_info(tasks)")
            }
            if "project_id" not in task_columns:
                self.connection.execute(
                    "ALTER TABLE tasks ADD COLUMN project_id INTEGER REFERENCES projects(id)"
                )
                default_project_id = self.connection.execute(
                    "SELECT id FROM projects ORDER BY id LIMIT 1"
                ).fetchone()["id"]
                self.connection.execute(
                    "UPDATE tasks SET project_id = ? WHERE project_id IS NULL",
                    (default_project_id,),
                )
            if "urgent" not in task_columns:
                self.connection.execute(
                    "ALTER TABLE tasks ADD COLUMN urgent INTEGER NOT NULL DEFAULT 0"
                )
            self.connection.execute(
                """CREATE TRIGGER IF NOT EXISTS tasks_require_project_on_insert
                   BEFORE INSERT ON tasks
                   WHEN NEW.project_id IS NULL
                   BEGIN
                       SELECT RAISE(ABORT, 'A project is required for every task');
                   END"""
            )
            self.connection.execute(
                """CREATE TRIGGER IF NOT EXISTS tasks_require_project_on_update
                   BEFORE UPDATE OF project_id ON tasks
                   WHEN NEW.project_id IS NULL
                   BEGIN
                       SELECT RAISE(ABORT, 'A project is required for every task');
                   END"""
            )
            self.connection.execute(
                """CREATE TABLE IF NOT EXISTS task_categories (
                    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
                    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
                    PRIMARY KEY (task_id, category_id)
                )"""
            )
            self.connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_tasks_project_id ON tasks(project_id)"
            )
            self.connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_tasks_sort ON tasks(completed ASC, updated_at DESC, id DESC)"
            )
            self.connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_task_categories_category_id ON task_categories(category_id)"
            )

    def _seed_categories_once(self):
        row = self.connection.execute(
            "SELECT value FROM app_meta WHERE key = 'default_categories_seeded'"
        ).fetchone()
        if row:
            return
        with self.connection:
            self.connection.executemany(
                "INSERT OR IGNORE INTO categories (name, color) VALUES (?, ?)",
                DEFAULT_CATEGORIES,
            )
            self.connection.execute(
                "INSERT OR REPLACE INTO app_meta (key, value) VALUES ('default_categories_seeded', '1')"
            )

    def get_categories(self):
        return self.connection.execute(
            "SELECT id, name, color FROM categories ORDER BY name COLLATE NOCASE"
        ).fetchall()

    def create_category(self, name: str, color: str):
        with self.connection:
            cursor = self.connection.execute(
                "INSERT INTO categories (name, color) VALUES (?, ?)",
                (name.strip(), color.upper()),
            )
        return cursor.lastrowid

    def update_category(self, category_id: int, name: str, color: str):
        with self.connection:
            self.connection.execute(
                "UPDATE categories SET name = ?, color = ? WHERE id = ?",
                (name.strip(), color.upper(), category_id),
            )

    def delete_category(self, category_id: int):
        with self.connection:
            self.connection.execute("DELETE FROM categories WHERE id = ?", (category_id,))

    def get_projects(self):
        return self.connection.execute(
            "SELECT id, name FROM projects ORDER BY name COLLATE NOCASE"
        ).fetchall()

    def create_project(self, name: str):
        with self.connection:
            cursor = self.connection.execute(
                "INSERT INTO projects (name) VALUES (?)", (name.strip(),)
            )
        return cursor.lastrowid

    def update_project(self, project_id: int, name: str):
        with self.connection:
            self.connection.execute(
                "UPDATE projects SET name = ? WHERE id = ?",
                (name.strip(), project_id),
            )

    def get_project_task_count(self, project_id: int):
        return self.connection.execute(
            "SELECT COUNT(*) FROM tasks WHERE project_id = ?", (project_id,)
        ).fetchone()[0]

    def delete_project(self, project_id: int):
        with self.connection:
            self.connection.execute("DELETE FROM projects WHERE id = ?", (project_id,))

    def get_tasks(self, project_id: int | None = None):
        query = """SELECT t.id, t.title, t.description, t.project_id, p.name AS project_name,
                          t.completed, t.urgent, t.created_at, t.updated_at
                   FROM tasks t
                   INNER JOIN projects p ON p.id = t.project_id"""
        parameters = ()
        if project_id is not None:
            query += " WHERE t.project_id = ?"
            parameters = (project_id,)
        query += " ORDER BY t.completed ASC, t.updated_at DESC, t.id DESC"
        task_rows = self.connection.execute(query, parameters).fetchall()
        if not task_rows:
            return []

        if project_id is not None:
            category_rows = self.connection.execute(
                """SELECT tc.task_id, c.id, c.name, c.color
                   FROM task_categories tc
                   INNER JOIN categories c ON c.id = tc.category_id
                   INNER JOIN tasks t ON t.id = tc.task_id
                   WHERE t.project_id = ?
                   ORDER BY c.name COLLATE NOCASE""",
                (project_id,),
            ).fetchall()
        else:
            category_rows = self.connection.execute(
                """SELECT tc.task_id, c.id, c.name, c.color
                   FROM task_categories tc
                   INNER JOIN categories c ON c.id = tc.category_id
                   ORDER BY c.name COLLATE NOCASE"""
            ).fetchall()

        categories_by_task: dict[int, list[dict]] = {}
        for row in category_rows:
            categories_by_task.setdefault(row["task_id"], []).append(
                {"id": row["id"], "name": row["name"], "color": row["color"]}
            )

        tasks = []
        for task in task_rows:
            item = dict(task)
            item["categories"] = categories_by_task.get(task["id"], [])
            tasks.append(item)
        return tasks

    def save_task(
        self,
        task_id,
        title: str,
        description: str,
        category_ids: list[int],
        project_id: int,
    ):
        with self.connection:
            if task_id is None:
                cursor = self.connection.execute(
                    "INSERT INTO tasks (title, description, project_id) VALUES (?, ?, ?)",
                    (title.strip(), description.strip(), project_id),
                )
                task_id = cursor.lastrowid
            else:
                self.connection.execute(
                    """UPDATE tasks
                       SET title = ?, description = ?, project_id = ?,
                           updated_at = CURRENT_TIMESTAMP
                       WHERE id = ?""",
                    (title.strip(), description.strip(), project_id, task_id),
                )
                self.connection.execute(
                    "DELETE FROM task_categories WHERE task_id = ?", (task_id,)
                )

            self.connection.executemany(
                "INSERT INTO task_categories (task_id, category_id) VALUES (?, ?)",
                [(task_id, category_id) for category_id in category_ids],
            )
        return task_id

    def set_completed(self, task_id: int, completed: bool):
        with self.connection:
            if completed:
                self.connection.execute(
                    """UPDATE tasks
                       SET completed = 1, urgent = 0, updated_at = CURRENT_TIMESTAMP
                       WHERE id = ?""",
                    (task_id,),
                )
            else:
                self.connection.execute(
                    """UPDATE tasks
                       SET completed = 0, updated_at = CURRENT_TIMESTAMP
                       WHERE id = ?""",
                    (task_id,),
                )

    def set_urgent(self, task_id: int, urgent: bool):
        with self.connection:
            self.connection.execute(
                """UPDATE tasks
                   SET urgent = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                (1 if urgent else 0, task_id),
            )

    def delete_task(self, task_id: int):
        with self.connection:
            self.connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))

    def get_meta(self, key: str, default: str | None = None) -> str | None:
        row = self.connection.execute(
            "SELECT value FROM app_meta WHERE key = ?",
            (key,),
        ).fetchone()
        return row["value"] if row else default

    def set_meta(self, key: str, value: str):
        with self.connection:
            self.connection.execute(
                "INSERT INTO app_meta (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )

    def close(self):
        self.connection.close()
