"""Lista de tarefas para desenvolvimento - CustomTkinter + SQLite."""

from __future__ import annotations

import re
import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, messagebox

import customtkinter as ctk


# -----------------------------------------------------------------------------
# Tema
# -----------------------------------------------------------------------------
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

APP_BG = "#F3F6FB"
WHITE = "#FFFFFF"
SIDEBAR = "#101B33"
SIDEBAR_HOVER = "#1B2B4B"
NEON_BLUE = "#168BFF"
NEON_BLUE_HOVER = "#0875E8"
TEXT = "#18243A"
MUTED = "#718096"
BORDER = "#E2E8F0"
SOFT_BLUE = "#E8F3FF"
COMPLETED_BG = "#ECFDF5"
COMPLETED_BORDER = "#BBF7D0"
URGENT_BG = "#FEF2F2"
URGENT_BORDER = "#FECACA"

DEFAULT_CATEGORIES = [
    ("Frontend", "#2563EB"),
    ("Backend", "#7C3AED"),
    ("Banco de Dados", "#0891B2"),
    ("Bug", "#DC2626"),
    ("Melhoria", "#16A34A"),
]


def app_font(size: int, weight: str | None = None, slant: str = "roman"):
    """Cria fontes aproximadamente 12% maiores para melhorar a leitura."""
    scaled_size = max(9, round(size * 1.12))
    return ctk.CTkFont(size=scaled_size, weight=weight, slant=slant)


# -----------------------------------------------------------------------------
# Persistência SQLite
# -----------------------------------------------------------------------------
class Database:
    def __init__(self, path: Path):
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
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
        task_rows = self.connection.execute(
            query, parameters
        ).fetchall()

        tasks = []
        for task in task_rows:
            categories = self.connection.execute(
                """SELECT c.id, c.name, c.color
                   FROM categories c
                   INNER JOIN task_categories tc ON tc.category_id = c.id
                   WHERE tc.task_id = ?
                   ORDER BY c.name COLLATE NOCASE""",
                (task["id"],),
            ).fetchall()
            item = dict(task)
            item["categories"] = [dict(category) for category in categories]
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

    def close(self):
        self.connection.close()


# -----------------------------------------------------------------------------
# Janela de criação/edição de categoria
# -----------------------------------------------------------------------------
def _color_luminance(hex_color: str) -> float:
    color = hex_color or NEON_BLUE
    r = int(color[1:3], 16)
    g = int(color[3:5], 16)
    b = int(color[5:7], 16)
    return 0.299 * r + 0.587 * g + 0.114 * b


def contrast_text_color(hex_color: str) -> str:
    """Return dark or light text color based on background luminance."""
    return TEXT if _color_luminance(hex_color) > 150 else WHITE


def is_very_light_color(hex_color: str) -> bool:
    """Return True for white or near-white colors that need a border on white cards."""
    return _color_luminance(hex_color) > 230


class CategoryEditor(ctk.CTkToplevel):
    def __init__(self, master, db: Database, category=None, on_save=None):
        super().__init__(master)
        self.db = db
        self.category = category
        self.on_save = on_save
        self.title("Editar categoria" if category else "Nova categoria")
        self.geometry("440x380")
        self.resizable(False, False)
        self.configure(fg_color=APP_BG)
        self.transient(master)
        self.grab_set()

        panel = ctk.CTkFrame(self, fg_color=WHITE, corner_radius=16)
        panel.pack(fill="both", expand=True, padx=18, pady=18)

        heading = "Editar categoria" if category else "Criar categoria"
        ctk.CTkLabel(
            panel, text=heading, font=app_font(22, weight="bold"), text_color=TEXT
        ).pack(anchor="w", padx=22, pady=(20, 4))
        ctk.CTkLabel(
            panel,
            text="Defina um nome e uma cor para identificar as tarefas.",
            text_color=MUTED,
            font=app_font(12),
        ).pack(anchor="w", padx=22, pady=(0, 18))

        ctk.CTkLabel(panel, text="Nome da categoria", text_color=TEXT, font=app_font(12)).pack(
            anchor="w", padx=22, pady=(0, 6)
        )
        self.name_entry = ctk.CTkEntry(panel, height=38, placeholder_text="Ex.: Testes")
        self.name_entry.pack(fill="x", padx=22)

        ctk.CTkLabel(panel, text="Cor", text_color=TEXT, font=app_font(12)).pack(
            anchor="w", padx=22, pady=(14, 6)
        )
        self.selected_color = category["color"] if category else NEON_BLUE
        self.color_button = ctk.CTkButton(
            panel,
            text="Escolher cor",
            height=38,
            border_width=1,
            border_color="#979DA2",
            command=self.choose_color,
        )
        self.color_button.pack(fill="x", padx=22)
        self._update_color_button()

        if category:
            self.name_entry.insert(0, category["name"])
        self.name_entry.focus_set()

        ctk.CTkButton(
            panel,
            text="Salvar categoria",
            height=40,
            fg_color=NEON_BLUE,
            hover_color=NEON_BLUE_HOVER,
            command=self.save,
        ).pack(fill="x", padx=22, pady=(22, 20))

    def _update_color_button(self):
        hex_color = self.selected_color or NEON_BLUE
        self.color_button.configure(
            fg_color=hex_color,
            hover_color=hex_color,
            text_color=contrast_text_color(hex_color),
        )

    def choose_color(self):
        initial = self.selected_color or NEON_BLUE
        try:
            selected = colorchooser.askcolor(color=initial, parent=self)[1]
        except tk.TclError:
            selected = None
        if selected:
            self.selected_color = selected.upper()
            self._update_color_button()

    def save(self):
        name = self.name_entry.get().strip()
        color = self.selected_color
        if not name:
            messagebox.showwarning("Campo obrigatório", "Informe o nome da categoria.", parent=self)
            return
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
            messagebox.showwarning(
                "Cor inválida", "Use uma cor no formato hexadecimal, por exemplo #168BFF.", parent=self
            )
            return
        try:
            if self.category:
                self.db.update_category(self.category["id"], name, color)
            else:
                self.db.create_category(name, color)
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Categoria existente", "Já existe uma categoria com esse nome.", parent=self
            )
            return
        if self.on_save:
            self.on_save()
        self.destroy()


# -----------------------------------------------------------------------------
# Gerenciador de categorias
# -----------------------------------------------------------------------------
class CategoryManager(ctk.CTkToplevel):
    def __init__(self, master, db: Database, on_change=None):
        super().__init__(master)
        self.db = db
        self.on_change = on_change
        self.title("Gerenciar categorias")
        self.geometry("650x560")
        self.minsize(560, 440)
        self.configure(fg_color=APP_BG)
        self.transient(master)
        self.grab_set()

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(22, 14))
        ctk.CTkLabel(
            header, text="Categorias", font=app_font(23, weight="bold"), text_color=TEXT
        ).pack(anchor="w")
        ctk.CTkLabel(
            header,
            text="Personalize as categorias usadas para classificar suas tarefas.",
            text_color=MUTED,
        ).pack(anchor="w", pady=(4, 0))

        self.list_frame = ctk.CTkScrollableFrame(
            self, fg_color=WHITE, corner_radius=14, border_width=1, border_color=BORDER
        )
        self.list_frame.pack(fill="both", expand=True, padx=24, pady=(0, 14))

        ctk.CTkButton(
            self,
            text="＋  Nova categoria",
            height=42,
            fg_color=NEON_BLUE,
            hover_color=NEON_BLUE_HOVER,
            command=self.add_category,
        ).pack(fill="x", padx=24, pady=(0, 22))

        self.refresh()

    def refresh(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        categories = self.db.get_categories()
        if not categories:
            ctk.CTkLabel(
                self.list_frame,
                text="Nenhuma categoria cadastrada.",
                text_color=MUTED,
            ).pack(pady=28)
        for category in categories:
            row = ctk.CTkFrame(
                self.list_frame, fg_color=APP_BG, corner_radius=10, height=58
            )
            row.pack(fill="x", padx=10, pady=6)
            row.pack_propagate(False)
            swatch = ctk.CTkFrame(row, fg_color=category["color"], corner_radius=5, width=8)
            swatch.pack(side="left", fill="y", padx=(10, 12), pady=10)
            ctk.CTkLabel(
                row,
                text=category["name"],
                text_color=TEXT,
                font=app_font(14, weight="bold"),
            ).pack(side="left", expand=True, anchor="w")
            ctk.CTkButton(
                row,
                text="Editar",
                width=68,
                height=30,
                fg_color=WHITE,
                text_color=TEXT,
                border_width=1,
                border_color=BORDER,
                hover_color=SOFT_BLUE,
                command=lambda item=dict(category): self.edit_category(item),
            ).pack(side="right", padx=(4, 8))
            ctk.CTkButton(
                row,
                text="Excluir",
                width=68,
                height=30,
                fg_color="#FEE2E2",
                text_color="#B91C1C",
                hover_color="#FECACA",
                command=lambda cid=category["id"], name=category["name"]: self.remove_category(cid, name),
            ).pack(side="right", padx=4)

    def add_category(self):
        CategoryEditor(self, self.db, on_save=self.changed)

    def edit_category(self, category):
        CategoryEditor(self, self.db, category=category, on_save=self.changed)

    def remove_category(self, category_id, name):
        confirmed = messagebox.askyesno(
            "Excluir categoria",
            f"Deseja excluir '{name}'? A categoria será removida das tarefas que a utilizam.",
            parent=self,
        )
        if confirmed:
            self.db.delete_category(category_id)
            self.changed()

    def changed(self):
        self.refresh()
        if self.on_change:
            self.on_change()


# -----------------------------------------------------------------------------
# Janela de criação/edição de projeto
# -----------------------------------------------------------------------------
class ProjectEditor(ctk.CTkToplevel):
    def __init__(self, master, db: Database, project=None, on_save=None):
        super().__init__(master)
        self.db = db
        self.project = project
        self.on_save = on_save
        self.title("Editar projeto" if project else "Novo projeto")
        self.geometry("440x330")
        self.resizable(False, False)
        self.configure(fg_color=APP_BG)
        self.transient(master)
        self.grab_set()

        panel = ctk.CTkFrame(self, fg_color=WHITE, corner_radius=16)
        panel.pack(fill="both", expand=True, padx=18, pady=18)
        ctk.CTkLabel(
            panel,
            text="Editar projeto" if project else "Criar projeto",
            font=app_font(22, weight="bold"),
            text_color=TEXT,
        ).pack(anchor="w", padx=22, pady=(20, 4))
        ctk.CTkLabel(
            panel,
            text="Informe o nome do projeto ao qual as tarefas pertencem.",
            text_color=MUTED,
            font=app_font(12),
        ).pack(anchor="w", padx=22, pady=(0, 18))
        ctk.CTkLabel(
            panel, text="Nome do projeto", text_color=TEXT, font=app_font(12)
        ).pack(anchor="w", padx=22, pady=(0, 6))
        self.name_entry = ctk.CTkEntry(
            panel, height=38, placeholder_text="Ex.: Aplicativo de finanças"
        )
        self.name_entry.pack(fill="x", padx=22)
        if project:
            self.name_entry.insert(0, project["name"])
        self.name_entry.focus_set()
        ctk.CTkButton(
            panel,
            text="Salvar projeto",
            height=40,
            fg_color=NEON_BLUE,
            hover_color=NEON_BLUE_HOVER,
            command=self.save,
        ).pack(fill="x", padx=22, pady=(22, 20))

    def save(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning(
                "Campo obrigatório", "Informe o nome do projeto.", parent=self
            )
            return
        try:
            if self.project:
                self.db.update_project(self.project["id"], name)
            else:
                self.db.create_project(name)
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Projeto existente",
                "Já existe um projeto com esse nome.",
                parent=self,
            )
            return
        if self.on_save:
            self.on_save()
        self.destroy()


# -----------------------------------------------------------------------------
# Gerenciador de projetos
# -----------------------------------------------------------------------------
class ProjectManager(ctk.CTkToplevel):
    def __init__(self, master, db: Database, on_change=None):
        super().__init__(master)
        self.db = db
        self.on_change = on_change
        self.title("Gerenciar projetos")
        self.geometry("650x560")
        self.minsize(560, 440)
        self.configure(fg_color=APP_BG)
        self.transient(master)
        self.grab_set()

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(22, 14))
        ctk.CTkLabel(
            header,
            text="Projetos",
            font=app_font(23, weight="bold"),
            text_color=TEXT,
        ).pack(anchor="w")
        ctk.CTkLabel(
            header,
            text="Organize as tarefas pelo projeto em desenvolvimento.",
            text_color=MUTED,
        ).pack(anchor="w", pady=(4, 0))

        self.list_frame = ctk.CTkScrollableFrame(
            self, fg_color=WHITE, corner_radius=14, border_width=1, border_color=BORDER
        )
        self.list_frame.pack(fill="both", expand=True, padx=24, pady=(0, 14))
        ctk.CTkButton(
            self,
            text="＋  Novo projeto",
            height=42,
            fg_color=NEON_BLUE,
            hover_color=NEON_BLUE_HOVER,
            command=self.add_project,
        ).pack(fill="x", padx=24, pady=(0, 22))
        self.refresh()

    def refresh(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        projects = self.db.get_projects()
        if not projects:
            ctk.CTkLabel(
                self.list_frame,
                text="Nenhum projeto cadastrado.",
                text_color=MUTED,
            ).pack(pady=28)
        for project in projects:
            row = ctk.CTkFrame(
                self.list_frame, fg_color=APP_BG, corner_radius=10, height=58
            )
            row.pack(fill="x", padx=10, pady=6)
            row.pack_propagate(False)
            ctk.CTkLabel(
                row,
                text=project["name"],
                text_color=TEXT,
                font=app_font(14, weight="bold"),
            ).pack(side="left", expand=True, anchor="w", padx=14)
            ctk.CTkButton(
                row,
                text="Editar",
                width=68,
                height=30,
                fg_color=WHITE,
                text_color=TEXT,
                border_width=1,
                border_color=BORDER,
                hover_color=SOFT_BLUE,
                command=lambda item=dict(project): self.edit_project(item),
            ).pack(side="right", padx=(4, 8))
            ctk.CTkButton(
                row,
                text="Excluir",
                width=68,
                height=30,
                fg_color="#FEE2E2",
                text_color="#B91C1C",
                hover_color="#FECACA",
                command=lambda item=dict(project): self.remove_project(item),
            ).pack(side="right", padx=4)

    def add_project(self):
        ProjectEditor(self, self.db, on_save=self.changed)

    def edit_project(self, project):
        ProjectEditor(self, self.db, project=project, on_save=self.changed)

    def remove_project(self, project):
        task_count = self.db.get_project_task_count(project["id"])
        if task_count:
            messagebox.showwarning(
                "Projeto com tarefas",
                f"'{project['name']}' ainda tem {task_count} tarefa(s). "
                "Mova ou exclua essas tarefas antes de excluir o projeto.",
                parent=self,
            )
            return
        confirmed = messagebox.askyesno(
            "Excluir projeto",
            f"Deseja excluir o projeto '{project['name']}'?",
            parent=self,
        )
        if confirmed:
            self.db.delete_project(project["id"])
            self.changed()

    def changed(self):
        self.refresh()
        if self.on_change:
            self.on_change()


# -----------------------------------------------------------------------------
# Janela de criação/edição de tarefa
# -----------------------------------------------------------------------------
class TaskEditor(ctk.CTkToplevel):
    def __init__(
        self,
        master,
        db: Database,
        task=None,
        project_id: int | None = None,
        on_save=None,
    ):
        super().__init__(master)
        self.db = db
        self.task = task
        self.on_save = on_save
        self.category_vars = {}
        self.project_ids = {}
        self.title("Editar tarefa" if task else "Nova tarefa")
        self.geometry("610x700")
        self.minsize(540, 600)
        self.configure(fg_color=APP_BG)
        self.transient(master)
        self.grab_set()

        scroll = ctk.CTkScrollableFrame(self, fg_color=APP_BG)
        scroll.pack(fill="both", expand=True, padx=16, pady=14)

        panel = ctk.CTkFrame(scroll, fg_color=WHITE, corner_radius=16)
        panel.pack(fill="both", expand=True, padx=3, pady=3)

        ctk.CTkLabel(
            panel,
            text="Editar tarefa" if task else "Adicionar tarefa",
            font=app_font(23, weight="bold"),
            text_color=TEXT,
        ).pack(anchor="w", padx=24, pady=(22, 4))
        ctk.CTkLabel(
            panel,
            text="Descreva o que precisa ser feito no desenvolvimento.",
            text_color=MUTED,
        ).pack(anchor="w", padx=24, pady=(0, 20))

        ctk.CTkLabel(panel, text="Projeto *", text_color=TEXT).pack(
            anchor="w", padx=24, pady=(0, 6)
        )
        projects = self.db.get_projects()
        self.project_ids = {item["name"]: item["id"] for item in projects}
        project_names = list(self.project_ids)
        selected_project_id = (
            task["project_id"]
            if task
            else project_id if project_id is not None else (
                projects[0]["id"] if projects else None
            )
        )
        selected_project_name = next(
            (
                item["name"]
                for item in projects
                if item["id"] == selected_project_id
            ),
            project_names[0] if project_names else "Nenhum projeto cadastrado",
        )
        self.project_var = tk.StringVar(value=selected_project_name)
        self.project_menu = ctk.CTkOptionMenu(
            panel,
            values=project_names or ["Nenhum projeto cadastrado"],
            variable=self.project_var,
            height=38,
            fg_color=SIDEBAR,
            button_color=SIDEBAR_HOVER,
            button_hover_color=SIDEBAR_HOVER,
        )
        self.project_menu.pack(fill="x", padx=24)
        if not project_names:
            self.project_menu.configure(state="disabled")

        ctk.CTkLabel(panel, text="Título *", text_color=TEXT).pack(anchor="w", padx=24, pady=(0, 6))
        self.title_entry = ctk.CTkEntry(
            panel, height=40, placeholder_text="Ex.: Criar tela de login"
        )
        self.title_entry.pack(fill="x", padx=24)

        ctk.CTkLabel(panel, text="Descrição", text_color=TEXT).pack(
            anchor="w", padx=24, pady=(16, 6)
        )
        self.description_box = ctk.CTkTextbox(panel, height=120, corner_radius=9)
        self.description_box.pack(fill="x", padx=24)

        ctk.CTkLabel(
            panel,
            text="Categorias",
            text_color=TEXT,
            font=app_font(14, weight="bold"),
        ).pack(anchor="w", padx=24, pady=(19, 4))
        ctk.CTkLabel(
            panel,
            text="Você pode selecionar mais de uma categoria.",
            text_color=MUTED,
            font=app_font(12),
        ).pack(anchor="w", padx=24, pady=(0, 10))

        category_grid = ctk.CTkFrame(panel, fg_color=APP_BG, corner_radius=10)
        category_grid.pack(fill="x", padx=24)
        categories = self.db.get_categories()
        selected_ids = {item["id"] for item in task["categories"]} if task else set()
        if categories:
            for index, category in enumerate(categories):
                variable = tk.BooleanVar(value=category["id"] in selected_ids)
                self.category_vars[category["id"]] = variable
                checkbox = ctk.CTkCheckBox(
                    category_grid,
                    text=category["name"],
                    variable=variable,
                    text_color=TEXT,
                    fg_color=category["color"],
                    hover_color=category["color"],
                    border_color=category["color"],
                    checkmark_color=WHITE,
                )
                checkbox.grid(
                    row=index // 2,
                    column=index % 2,
                    sticky="w",
                    padx=14,
                    pady=11,
                )
            category_grid.grid_columnconfigure(0, weight=1)
            category_grid.grid_columnconfigure(1, weight=1)
        else:
            ctk.CTkLabel(
                category_grid,
                text="Nenhuma categoria cadastrada. Você pode criá-las na área de categorias.",
                text_color=MUTED,
                wraplength=450,
            ).pack(padx=14, pady=16)

        if task:
            self.title_entry.insert(0, task["title"])
            self.description_box.insert("1.0", task["description"])
        self.title_entry.focus_set()

        ctk.CTkButton(
            panel,
            text="Salvar tarefa",
            height=43,
            fg_color=NEON_BLUE,
            hover_color=NEON_BLUE_HOVER,
            command=self.save,
        ).pack(fill="x", padx=24, pady=(23, 24))

    def save(self):
        title = self.title_entry.get().strip()
        description = self.description_box.get("1.0", "end").strip()
        if not title:
            messagebox.showwarning("Campo obrigatório", "Informe um título para a tarefa.", parent=self)
            self.title_entry.focus_set()
            return
        project_id = self.project_ids.get(self.project_var.get())
        if project_id is None:
            messagebox.showwarning(
                "Projeto obrigatório",
                "Cadastre um projeto antes de salvar a tarefa.",
                parent=self,
            )
            return
        selected_ids = [category_id for category_id, var in self.category_vars.items() if var.get()]
        try:
            self.db.save_task(
                self.task["id"] if self.task else None,
                title,
                description,
                selected_ids,
                project_id,
            )
        except sqlite3.Error as error:
            messagebox.showerror("Erro ao salvar", f"Não foi possível salvar a tarefa.\n{error}", parent=self)
            return
        if self.on_save:
            self.on_save()
        self.destroy()


# -----------------------------------------------------------------------------
# Aplicação principal
# -----------------------------------------------------------------------------
class CodarefaApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.db = Database(Path(__file__).with_name("codarefa.db"))
        self.title("Codarefa | Lista de tarefas")
        self.geometry("1160x780")
        self.minsize(900, 650)
        self.configure(fg_color=APP_BG)
        self.protocol("WM_DELETE_WINDOW", self.close_app)

        self.status_filter = "all"
        self.selected_category_id = None
        self.selected_project_id = None
        self.project_filter_options = {"Todos os projetos": None}
        self.search_text = ""
        self.header_visible = True

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_content()
        self.refresh_all()

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=238, corner_radius=0, fg_color=SIDEBAR)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_rowconfigure(4, weight=1)

        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=20, pady=(26, 34))
        logo = ctk.CTkFrame(brand, fg_color=NEON_BLUE, corner_radius=9, width=38, height=38)
        logo.pack(side="left")
        logo.pack_propagate(False)
        ctk.CTkLabel(
            logo, text="</>", text_color=WHITE, font=app_font(15, weight="bold")
        ).place(relx=0.5, rely=0.5, anchor="center")
        brand_text = ctk.CTkFrame(brand, fg_color="transparent")
        brand_text.pack(side="left", padx=10)
        ctk.CTkLabel(
            brand_text,
            text="CODAREFA",
            text_color=WHITE,
            font=app_font(16, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_text,
            text="WORKSPACE",
            text_color="#8FA4C7",
            font=app_font(9, weight="bold"),
        ).pack(anchor="w", pady=(1, 0))

        ctk.CTkLabel(
            self.sidebar,
            text="VISUALIZAÇÃO",
            text_color="#8295B8",
            font=app_font(10, weight="bold"),
        ).pack(anchor="w", padx=22, pady=(0, 10))

        self.nav_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.nav_frame.pack(fill="x", padx=12)
        self.status_buttons = {}
        nav_items = [
            ("all", "▦   Todas as tarefas"),
            ("urgent", "⚠  Urgentes"),
            ("pending", "◷   Pendentes"),
            ("completed", "✓   Concluídas"),
        ]
        for key, label in nav_items:
            button = ctk.CTkButton(
                self.nav_frame,
                text=label,
                anchor="w",
                height=40,
                corner_radius=8,
                fg_color="transparent",
                hover_color=SIDEBAR_HOVER,
                text_color="#D8E2F2",
                font=app_font(13),
                command=lambda value=key: self.select_status(value),
            )
            button.pack(fill="x", pady=2)
            self.status_buttons[key] = button

        ctk.CTkFrame(self.sidebar, height=1, fg_color="#2B3A58").pack(
            fill="x", padx=20, pady=20
        )

        category_heading = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        category_heading.pack(fill="x", padx=22, pady=(0, 8))
        ctk.CTkLabel(
            category_heading,
            text="CATEGORIAS",
            text_color="#8295B8",
            font=app_font(10, weight="bold"),
        ).pack(side="left")
        self.category_count_label = ctk.CTkLabel(
            category_heading, text="", text_color="#8295B8", font=app_font(10)
        )
        self.category_count_label.pack(side="right")

        self.category_nav = ctk.CTkScrollableFrame(
            self.sidebar, fg_color="transparent", corner_radius=0
        )
        self.category_nav.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        footer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        footer.pack(fill="x", padx=12, pady=(0, 18))
        ctk.CTkButton(
            footer,
            text="▣   Gerenciar projetos",
            anchor="w",
            height=42,
            fg_color="#1D2B49",
            hover_color="#2A3D61",
            text_color=WHITE,
            font=app_font(13, weight="bold"),
            command=self.open_project_manager,
        ).pack(fill="x", pady=(0, 6))
        ctk.CTkButton(
            footer,
            text="⚙   Gerenciar categorias",
            anchor="w",
            height=42,
            fg_color="#1D2B49",
            hover_color="#2A3D61",
            text_color=WHITE,
            font=app_font(13, weight="bold"),
            command=self.open_category_manager,
        ).pack(fill="x")

    def _build_content(self):
        self.content = ctk.CTkFrame(self, fg_color=APP_BG, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(3, weight=1)

        header_toggle_bar = ctk.CTkFrame(self.content, fg_color="transparent")
        header_toggle_bar.grid(row=0, column=0, sticky="ew", padx=32, pady=(14, 0))
        self.header_toggle_btn = ctk.CTkButton(
            header_toggle_bar,
            text="▾  Ocultar cabeçalho",
            width=150,
            height=26,
            corner_radius=6,
            fg_color="transparent",
            hover_color="#E6EDF7",
            text_color=MUTED,
            font=app_font(11, weight="bold"),
            anchor="w",
            cursor="hand2",
            command=self.toggle_header,
        )
        self.header_toggle_btn.pack(side="left")

        self.header_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        self.header_frame.grid(row=1, column=0, sticky="ew")
        self.header_frame.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=32, pady=(10, 18))
        top.grid_columnconfigure(0, weight=1)
        title_box = ctk.CTkFrame(top, fg_color="transparent")
        title_box.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            title_box,
            text="PAINEL DE DESENVOLVIMENTO",
            text_color=NEON_BLUE,
            font=app_font(10, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_box,
            text="Sua lista de tarefas",
            text_color=TEXT,
            font=app_font(27, weight="bold"),
        ).pack(anchor="w", pady=(3, 0))
        ctk.CTkLabel(
            title_box,
            text="Tudo o que precisa ser implementado nos seus projetos.",
            text_color=MUTED,
            font=app_font(12),
        ).pack(anchor="w", pady=(3, 0))
        ctk.CTkButton(
            top,
            text="＋  Nova tarefa",
            width=148,
            height=42,
            fg_color=NEON_BLUE,
            hover_color=NEON_BLUE_HOVER,
            font=app_font(13, weight="bold"),
            command=self.add_task,
        ).grid(row=0, column=1, sticky="e", padx=(18, 0))

        self.stats_frame = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.stats_frame.grid(row=1, column=0, sticky="ew", padx=32, pady=(0, 20))
        for column in range(4):
            self.stats_frame.grid_columnconfigure(column, weight=1)
        self.stat_values = {}
        stats = [
            ("total", "TOTAL DE TAREFAS", "#168BFF"),
            ("urgent", "URGENTES", "#DC2626"),
            ("pending", "PENDENTES", "#D97706"),
            ("completed", "CONCLUÍDAS", "#16A34A"),
        ]
        for index, (key, label, color) in enumerate(stats):
            card = ctk.CTkFrame(
                self.stats_frame,
                fg_color=WHITE,
                corner_radius=12,
                border_width=1,
                border_color=BORDER,
                height=120,
            )
            card.grid(row=0, column=index, sticky="ew", padx=(0 if index == 0 else 8, 8 if index < 3 else 0))
            card.grid_propagate(False)
            ctk.CTkLabel(
                card, text=label, text_color=MUTED, font=app_font(9, weight="bold")
            ).pack(anchor="w", padx=17, pady=(14, 2))
            value_label = ctk.CTkLabel(
                card, text="0", text_color=color, font=app_font(25, weight="bold")
            )
            value_label.pack(anchor="w", padx=17, pady=(0, 14))
            self.stat_values[key] = value_label

        toolbar = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        toolbar.grid(row=2, column=0, sticky="ew", padx=32, pady=(0, 12))
        toolbar.grid_columnconfigure(1, weight=1)
        self.project_filter = ctk.CTkOptionMenu(
            toolbar,
            values=["Todos os projetos"],
            width=220,
            height=40,
            fg_color=SIDEBAR,
            button_color=SIDEBAR_HOVER,
            button_hover_color=SIDEBAR_HOVER,
            command=self.select_project,
        )
        self.project_filter.grid(row=0, column=0, sticky="w", padx=(0, 12))
        self.search_entry = ctk.CTkEntry(
            toolbar,
            height=40,
            corner_radius=9,
            border_color=BORDER,
            fg_color=WHITE,
            placeholder_text="⌕   Buscar tarefa pelo título ou descrição...",
        )
        self.search_entry.grid(row=0, column=1, sticky="ew")
        self.search_entry.bind("<KeyRelease>", self.on_search)
        self.section_label = ctk.CTkLabel(
            self.content,
            text="Todas as tarefas",
            text_color=TEXT,
            font=app_font(15, weight="bold"),
        )
        self.section_label.grid(row=2, column=0, sticky="w", padx=34, pady=(0, 10))

        self.task_list = ctk.CTkScrollableFrame(
            self.content,
            fg_color="transparent",
            corner_radius=0,
        )
        self.task_list.grid(row=3, column=0, sticky="nsew", padx=26, pady=(0, 20))
        self.task_list.grid_columnconfigure(0, weight=1)

    def toggle_header(self):
        self.header_visible = not self.header_visible
        if self.header_visible:
            self.header_frame.grid()
            self.header_toggle_btn.configure(text="▾  Ocultar cabeçalho")
            self.section_label.grid_configure(pady=(0, 10))
        else:
            self.header_frame.grid_remove()
            self.header_toggle_btn.configure(text="▸  Mostrar cabeçalho")
            self.section_label.grid_configure(pady=(12, 10))

    def refresh_all(self):
        project_ids = {item["id"] for item in self.db.get_projects()}
        if self.selected_project_id not in project_ids:
            self.selected_project_id = None
        if self.selected_category_id is not None:
            category_ids = {item["id"] for item in self.db.get_categories()}
            if self.selected_category_id not in category_ids:
                self.selected_category_id = None
        self.refresh_project_filter()
        self.refresh_sidebar()
        self.refresh_tasks()

    def refresh_project_filter(self):
        projects = self.db.get_projects()
        options = {"Todos os projetos": None}
        for project in projects:
            label = project["name"]
            if label in options:
                label = f"{label} (#{project['id']})"
            while label in options:
                label = f"{label} (projeto)"
            options[label] = project["id"]
        self.project_filter_options = options
        self.project_filter.configure(values=list(options))
        selected_label = next(
            (
                label
                for label, project_id in options.items()
                if project_id == self.selected_project_id
            ),
            "Todos os projetos",
        )
        self.project_filter.set(selected_label)

    def refresh_sidebar(self):
        for key, button in self.status_buttons.items():
            active = self.status_filter == key and self.selected_category_id is None
            button.configure(
                fg_color=SIDEBAR_HOVER if active else "transparent",
                text_color=WHITE if active else "#D8E2F2",
            )

        for widget in self.category_nav.winfo_children():
            widget.destroy()
        categories = self.db.get_categories()
        self.category_count_label.configure(text=str(len(categories)))

        all_categories_button = ctk.CTkButton(
            self.category_nav,
            text="◉   Todas as categorias",
            anchor="w",
            height=36,
            fg_color=SIDEBAR_HOVER if self.selected_category_id is None else "transparent",
            hover_color=SIDEBAR_HOVER,
            text_color=WHITE if self.selected_category_id is None else "#C4D0E4",
            font=app_font(12),
            command=self.clear_category_filter,
        )
        all_categories_button.pack(fill="x", pady=2)
        for category in categories:
            active = self.selected_category_id == category["id"]
            row = ctk.CTkFrame(
                self.category_nav,
                fg_color=SIDEBAR_HOVER if active else "transparent",
                corner_radius=8,
            )
            row.pack(fill="x", pady=2)
            dot = ctk.CTkFrame(row, width=9, height=9, corner_radius=5, fg_color=category["color"])
            dot.pack(side="left", padx=(12, 9), pady=12)
            button = ctk.CTkButton(
                row,
                text=category["name"],
                anchor="w",
                height=36,
                fg_color="transparent",
                hover_color=SIDEBAR_HOVER,
                text_color=WHITE if active else "#C4D0E4",
                font=app_font(12),
                command=lambda cid=category["id"]: self.select_category(cid),
            )
            button.pack(side="left", fill="x", expand=True)

    def refresh_tasks(self):
        all_tasks = self.db.get_tasks(self.selected_project_id)
        total = len(all_tasks)
        urgent = sum(1 for item in all_tasks if item["urgent"])
        completed = sum(1 for item in all_tasks if item["completed"])
        pending = total - completed
        self.stat_values["total"].configure(text=str(total))
        self.stat_values["urgent"].configure(text=str(urgent))
        self.stat_values["pending"].configure(text=str(pending))
        self.stat_values["completed"].configure(text=str(completed))

        category_name = None
        if self.selected_category_id is not None:
            category = next(
                (item for item in self.db.get_categories() if item["id"] == self.selected_category_id),
                None,
            )
            if category:
                category_name = category["name"]
            else:
                self.selected_category_id = None

        status_names = {"all": "Todas as tarefas", "urgent": "Tarefas urgentes", "pending": "Tarefas pendentes", "completed": "Tarefas concluídas"}
        heading = status_names[self.status_filter]
        if category_name:
            heading = category_name
        project_name = next(
            (
                item["name"]
                for item in self.db.get_projects()
                if item["id"] == self.selected_project_id
            ),
            None,
        )
        if project_name:
            heading = f"{project_name} · {heading}"
        self.section_label.configure(text=heading)

        filtered = []
        needle = self.search_text.casefold()
        for task in all_tasks:
            if self.status_filter == "urgent" and not task["urgent"]:
                continue
            if self.status_filter == "pending" and task["completed"]:
                continue
            if self.status_filter == "completed" and not task["completed"]:
                continue
            if self.selected_category_id is not None and not any(
                category["id"] == self.selected_category_id for category in task["categories"]
            ):
                continue
            if needle and needle not in (task["title"] + " " + task["description"]).casefold():
                continue
            filtered.append(task)

        for widget in self.task_list.winfo_children():
            widget.destroy()
        if not filtered:
            empty = ctk.CTkFrame(self.task_list, fg_color=WHITE, corner_radius=14, border_width=1, border_color=BORDER)
            empty.grid(row=0, column=0, sticky="ew", padx=8, pady=10)
            ctk.CTkLabel(
                empty,
                text="⌕" if self.search_text else "✓",
                text_color=NEON_BLUE,
                font=app_font(30, weight="bold"),
            ).pack(pady=(25, 4))
            ctk.CTkLabel(
                empty,
                text="Nenhuma tarefa encontrada",
                text_color=TEXT,
                font=app_font(15, weight="bold"),
            ).pack()
            ctk.CTkLabel(
                empty,
                text="Adicione uma nova tarefa ou altere os filtros de busca.",
                text_color=MUTED,
                font=app_font(12),
            ).pack(pady=(5, 25))
            return

        for index, task in enumerate(filtered):
            self._create_task_card(task, index)

    def _create_task_card(self, task, index):
        if task["completed"]:
            card_bg = COMPLETED_BG
            card_border = COMPLETED_BORDER
        elif task["urgent"]:
            card_bg = URGENT_BG
            card_border = URGENT_BORDER
        else:
            card_bg = WHITE
            card_border = BORDER

        card = ctk.CTkFrame(
            self.task_list,
            fg_color=card_bg,
            corner_radius=12,
            border_width=1,
            border_color=card_border,
        )
        card.grid(row=index, column=0, sticky="ew", padx=8, pady=6)
        card.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=17, pady=(13, 4))
        header.grid_columnconfigure(0, weight=1)
        title_text = ("✓  " if task["completed"] else "") + task["title"]
        ctk.CTkLabel(
            header,
            text=title_text,
            text_color=MUTED if task["completed"] else TEXT,
            font=app_font(14, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        if not task["completed"]:
            urgent_var = tk.BooleanVar(value=bool(task["urgent"]))
            ctk.CTkCheckBox(
                header,
                text="Urgente",
                variable=urgent_var,
                text_color=MUTED,
                font=app_font(11),
                fg_color="#DC2626",
                hover_color="#B91C1C",
                command=lambda tid=task["id"], var=urgent_var: self.toggle_urgent(tid, var.get()),
            ).grid(row=0, column=1, sticky="e", padx=(10, 12))
        variable = tk.BooleanVar(value=bool(task["completed"]))
        ctk.CTkCheckBox(
            header,
            text="Concluída",
            variable=variable,
            text_color=MUTED,
            font=app_font(11),
            fg_color="#16A34A",
            hover_color="#119742",
            command=lambda tid=task["id"], var=variable: self.toggle_task(tid, var.get()),
        ).grid(row=0, column=2, sticky="e")

        if task["description"]:
            ctk.CTkLabel(
                card,
                text=task["description"],
                text_color=MUTED,
                font=app_font(12),
                anchor="w",
                justify="left",
                wraplength=760,
            ).grid(row=1, column=0, sticky="ew", padx=19, pady=(2, 9))

        tags_row = ctk.CTkFrame(card, fg_color="transparent")
        tags_row.grid(row=2, column=0, sticky="ew", padx=17, pady=(3, 11))
        if self.selected_project_id is None:
            ctk.CTkLabel(
                tags_row,
                text=task["project_name"],
                fg_color=SOFT_BLUE,
                text_color="#145DA0",
                corner_radius=6,
                font=app_font(10, weight="bold"),
            ).pack(side="left", padx=(0, 6))
        if task["categories"]:
            for category in task["categories"]:
                badge = ctk.CTkFrame(
                    tags_row,
                    fg_color=category["color"],
                    corner_radius=6,
                    border_width=1 if is_very_light_color(category["color"]) else 0,
                    border_color="#CBD5E1",
                )
                badge.pack(side="left", padx=(0, 6))
                ctk.CTkLabel(
                    badge,
                    text=category["name"],
                    fg_color="transparent",
                    text_color=contrast_text_color(category["color"]),
                    font=app_font(10, weight="bold"),
                ).pack(padx=6, pady=2)
        else:
            ctk.CTkLabel(
                tags_row,
                text="Sem categorias",
                text_color="#94A3B8",
                font=app_font(10, slant="italic"),
            ).pack(side="left")

        actions = ctk.CTkFrame(tags_row, fg_color="transparent")
        actions.pack(side="right")
        copy_button = ctk.CTkButton(
            actions,
            text="Copiar",
            width=62,
            height=28,
            fg_color=WHITE,
            hover_color="#F1F5F9",
            text_color="#64748B",
            border_width=1,
            border_color="#CBD5E1",
            corner_radius=6,
            font=app_font(11),
        )
        copy_button.configure(
            command=lambda item=task, button=copy_button: self.copy_task(item, button)
        )
        copy_button.pack(side="left", padx=(4, 0))
        ctk.CTkButton(
            actions,
            text="Editar",
            width=62,
            height=28,
            fg_color=SOFT_BLUE,
            hover_color="#D5E9FF",
            text_color="#145DA0",
            font=app_font(11),
            command=lambda item=task: self.edit_task(item),
        ).pack(side="left", padx=(6, 0))
        ctk.CTkButton(
            actions,
            text="Excluir",
            width=62,
            height=28,
            fg_color="#FEE2E2",
            hover_color="#FECACA",
            text_color="#B91C1C",
            font=app_font(11),
            command=lambda tid=task["id"], title=task["title"]: self.remove_task(tid, title),
        ).pack(side="left", padx=(6, 0))

        def toggle_from_card(_event):
            self.toggle_task(task["id"], not bool(task["completed"]))
            return "break"

        def bind_card_surface(widget):
            if isinstance(widget, (ctk.CTkButton, ctk.CTkCheckBox)):
                return
            widget.bind("<Button-1>", toggle_from_card)
            for child in widget.winfo_children():
                bind_card_surface(child)

        bind_card_surface(card)

    def select_status(self, status):
        self.status_filter = status
        self.selected_category_id = None
        self.refresh_sidebar()
        self.refresh_tasks()

    def select_category(self, category_id):
        self.selected_category_id = category_id
        self.refresh_sidebar()
        self.refresh_tasks()

    def select_project(self, choice):
        self.selected_project_id = self.project_filter_options.get(choice)
        self.refresh_sidebar()
        self.refresh_tasks()

    def clear_category_filter(self):
        self.selected_category_id = None
        self.refresh_sidebar()
        self.refresh_tasks()

    def on_search(self, _event=None):
        self.search_text = self.search_entry.get().strip()
        self.refresh_tasks()

    def add_task(self):
        TaskEditor(
            self,
            self.db,
            project_id=self.selected_project_id,
            on_save=self.refresh_all,
        )

    def edit_task(self, task):
        TaskEditor(self, self.db, task=task, on_save=self.refresh_all)

    def copy_task(self, task, button):
        content = task["title"]
        if task["description"]:
            content += f"\n\n{task['description']}"
        self.clipboard_clear()
        self.clipboard_append(content)
        self.update()
        button.configure(text="Copiado!")
        button.after(1500, lambda: button.configure(text="Copiar"))

    def toggle_task(self, task_id, completed):
        self.db.set_completed(task_id, completed)
        self.refresh_tasks()

    def toggle_urgent(self, task_id, urgent):
        self.db.set_urgent(task_id, urgent)
        self.refresh_tasks()

    def remove_task(self, task_id, title):
        confirmed = messagebox.askyesno(
            "Excluir tarefa", f"Deseja excluir a tarefa '{title}'?", parent=self
        )
        if confirmed:
            self.db.delete_task(task_id)
            self.refresh_tasks()

    def open_category_manager(self):
        CategoryManager(self, self.db, on_change=self.refresh_all)

    def open_project_manager(self):
        ProjectManager(self, self.db, on_change=self.refresh_all)

    def close_app(self):
        self.db.close()
        self.destroy()


if __name__ == "__main__":
    app = CodarefaApp()
    app.mainloop()
