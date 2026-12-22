"""Janela principal do aplicativo Codarefa."""

from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from config.paths import get_database_path, get_asset_path

import customtkinter as ctk

from config.settings import (
    APP_BG,
    APP_GEOMETRY,
    APP_MIN_SIZE,
    APP_TITLE,
    BORDER,
    COMPLETED_BG,
    COMPLETED_BORDER,
    MUTED,
    NEON_BLUE,
    NEON_BLUE_HOVER,
    SIDEBAR,
    SIDEBAR_HOVER,
    SOFT_BLUE,
    TEXT,
    URGENT_BG,
    URGENT_BORDER,
    WHITE,
)
from database.database import Database
from utils.colors import contrast_text_color, is_very_light_color
from utils.ui import app_font, configure_fast_scroll
from views.category_windows import CategoryManager
from views.project_windows import ProjectManager
from views.task_editor import TaskEditor


class CodarefaApp(ctk.CTk):
    """Janela principal da lista de tarefas."""

    def __init__(self, db_path: Path | None = None):
        super().__init__()
        self.iconbitmap(str(get_asset_path("codarefa.ico")))
        self.db = Database(db_path or get_database_path())
        self.title(APP_TITLE)
        self.geometry(APP_GEOMETRY)
        self.minsize(*APP_MIN_SIZE)
        self.configure(fg_color=APP_BG)
        self.protocol("WM_DELETE_WINDOW", self.close_app)

        self.status_filter = "all"
        self.selected_category_id = None
        self.selected_project_id = None
        self.project_filter_options = {"Todos os projetos": None}
        self.search_text = ""
        self.header_visible = True
        self._projects = []
        self._categories = []
        self._all_tasks = []
        self._card_cache = {}
        self._empty_frame = None
        self._empty_icon_label = None
        self._category_rows = {}
        self._all_categories_button = None
        self._search_after_id = None
        self._render_after_id = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_content()
        self._load_saved_filters()
        self.refresh_all()
        self._update_sidebar_selection()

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
        configure_fast_scroll(self.category_nav)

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
        configure_fast_scroll(self.task_list)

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
        self._projects = self.db.get_projects()
        self._categories = self.db.get_categories()
        project_ids = {item["id"] for item in self._projects}
        if self.selected_project_id not in project_ids:
            self.selected_project_id = None
        if self.selected_category_id is not None:
            category_ids = {item["id"] for item in self._categories}
            if self.selected_category_id not in category_ids:
                self.selected_category_id = None
        self.refresh_project_filter()
        self.refresh_sidebar()
        self.refresh_tasks(reload_db=True)

    def refresh_project_filter(self):
        projects = self._projects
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
        for widget in self.category_nav.winfo_children():
            widget.destroy()
        self._category_rows.clear()
        categories = self._categories
        self.category_count_label.configure(text=str(len(categories)))

        self._all_categories_button = ctk.CTkButton(
            self.category_nav,
            text="◉   Todas as categorias",
            anchor="w",
            height=36,
            fg_color="transparent",
            hover_color=SIDEBAR_HOVER,
            text_color="#C4D0E4",
            font=app_font(12),
            command=self.clear_category_filter,
        )
        self._all_categories_button.pack(fill="x", pady=2)
        for category in categories:
            row = ctk.CTkFrame(
                self.category_nav,
                fg_color="transparent",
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
                text_color="#C4D0E4",
                font=app_font(12),
                command=lambda cid=category["id"]: self.select_category(cid),
            )
            button.pack(side="left", fill="x", expand=True)
            self._category_rows[category["id"]] = (row, button)

        self._update_sidebar_selection()

    def _update_sidebar_selection(self):
        for key, button in self.status_buttons.items():
            active = self.status_filter == key and self.selected_category_id is None
            button.configure(
                fg_color=SIDEBAR_HOVER if active else "transparent",
                text_color=WHITE if active else "#D8E2F2",
            )

        if self._all_categories_button is not None:
            all_active = self.selected_category_id is None
            self._all_categories_button.configure(
                fg_color=SIDEBAR_HOVER if all_active else "transparent",
                text_color=WHITE if all_active else "#C4D0E4",
            )

        for category_id, (row, button) in self._category_rows.items():
            active = self.selected_category_id == category_id
            row.configure(fg_color=SIDEBAR_HOVER if active else "transparent")
            button.configure(text_color=WHITE if active else "#C4D0E4")

    def _task_card_signature(self, task):
        return (
            task["title"],
            task["description"],
            task["project_id"],
            task["project_name"] if self.selected_project_id is None else None,
            bool(task["completed"]),
            bool(task["urgent"]),
            tuple((c["id"], c["name"], c["color"]) for c in task["categories"]),
        )

    def _show_empty_state(self):
        if self._empty_frame is None:
            self._empty_frame = ctk.CTkFrame(
                self.task_list, fg_color=WHITE, corner_radius=14, border_width=1, border_color=BORDER
            )
            self._empty_icon_label = ctk.CTkLabel(
                self._empty_frame,
                text="⌕" if self.search_text else "✓",
                text_color=NEON_BLUE,
                font=app_font(30, weight="bold"),
            )
            self._empty_icon_label.pack(pady=(25, 4))
            ctk.CTkLabel(
                self._empty_frame,
                text="Nenhuma tarefa encontrada",
                text_color=TEXT,
                font=app_font(15, weight="bold"),
            ).pack()
            ctk.CTkLabel(
                self._empty_frame,
                text="Adicione uma nova tarefa ou altere os filtros de busca.",
                text_color=MUTED,
                font=app_font(12),
            ).pack(pady=(5, 25))
        else:
            self._empty_icon_label.configure(text="⌕" if self.search_text else "✓")
        self._empty_frame.grid(row=0, column=0, sticky="ew", padx=8, pady=10)

    def _render_task_batch(self, items, start_index: int, batch_size: int = 15):
        self._render_after_id = None
        end_index = min(start_index + batch_size, len(items))
        for index in range(start_index, end_index):
            task = items[index]
            task_id = task["id"]
            signature = self._task_card_signature(task)
            cached = self._card_cache.get(task_id)
            if cached is not None and cached[0] == signature:
                cached[1].grid(row=index, column=0, sticky="ew", padx=8, pady=6)
            else:
                if cached is not None:
                    cached[1].destroy()
                card = self._create_task_card(task, index)
                self._card_cache[task_id] = (signature, card)

        if end_index < len(items):
            self._render_after_id = self.after(
                1, lambda: self._render_task_batch(items, end_index, batch_size)
            )

    def refresh_tasks(self, reload_db: bool = True):
        if reload_db:
            self._all_tasks = self.db.get_tasks(self.selected_project_id)
        all_tasks = self._all_tasks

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
                (item for item in self._categories if item["id"] == self.selected_category_id),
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
                for item in self._projects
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

        if self._render_after_id is not None:
            self.after_cancel(self._render_after_id)
            self._render_after_id = None

        valid_ids = {task["id"] for task in all_tasks}
        for task_id in list(self._card_cache):
            if task_id not in valid_ids:
                self._card_cache.pop(task_id)[1].destroy()

        filtered_ids = {task["id"] for task in filtered}
        for task_id, (_, card) in self._card_cache.items():
            if task_id not in filtered_ids:
                card.grid_remove()

        if not filtered:
            self._show_empty_state()
            return

        if self._empty_frame is not None:
            self._empty_frame.grid_remove()

        self._render_task_batch(filtered, 0, batch_size=20)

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

        return card

    def select_status(self, status):
        self.status_filter = status
        self.selected_category_id = None
        self._update_sidebar_selection()
        self._save_filters()
        self.refresh_tasks(reload_db=False)

    def select_category(self, category_id):
        self.selected_category_id = category_id
        self._update_sidebar_selection()
        self._save_filters()
        self.refresh_tasks(reload_db=False)

    def select_project(self, choice):
        self.selected_project_id = self.project_filter_options.get(choice)
        self._update_sidebar_selection()
        self._save_filters()
        self.refresh_tasks(reload_db=True)

    def clear_category_filter(self):
        self.selected_category_id = None
        self._update_sidebar_selection()
        self._save_filters()
        self.refresh_tasks(reload_db=False)

    def on_search(self, _event=None):
        new_text = self.search_entry.get().strip()
        if new_text == self.search_text and self._search_after_id is None:
            return
        if self._search_after_id is not None:
            self.after_cancel(self._search_after_id)
        self._search_after_id = self.after(150, self._apply_search)

    def _apply_search(self):
        self._search_after_id = None
        new_text = self.search_entry.get().strip()
        if new_text != self.search_text:
            self.search_text = new_text
            self._save_filters()
            self.refresh_tasks(reload_db=False)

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
        self.update_idletasks()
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

    def _load_saved_filters(self):
        raw = self.db.get_meta("saved_filters")
        if not raw:
            return
        try:
            data = json.loads(raw)
        except (TypeError, ValueError):
            return
        if not isinstance(data, dict):
            return

        status = data.get("status_filter", "all")
        if status in self.status_buttons:
            self.status_filter = status

        category_id = data.get("selected_category_id")
        if isinstance(category_id, int):
            self.selected_category_id = category_id

        project_id = data.get("selected_project_id")
        if isinstance(project_id, int):
            self.selected_project_id = project_id

        search_text = data.get("search_text", "")
        if isinstance(search_text, str) and search_text:
            self.search_text = search_text
            self.search_entry.delete(0, "end")
            self.search_entry.insert(0, search_text)

    def _save_filters(self):
        payload = {
            "status_filter": self.status_filter,
            "selected_category_id": self.selected_category_id,
            "selected_project_id": self.selected_project_id,
            "search_text": self.search_text,
        }
        self.db.set_meta("saved_filters", json.dumps(payload))

    def close_app(self):
        if self._search_after_id is not None:
            self.after_cancel(self._search_after_id)
            self._search_after_id = None
        if self._render_after_id is not None:
            self.after_cancel(self._render_after_id)
            self._render_after_id = None
        self.search_text = self.search_entry.get().strip()
        self._save_filters()
        self.db.close()
        self.destroy()
