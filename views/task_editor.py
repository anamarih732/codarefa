"""Janela de cadastro e edição de tarefas."""

from __future__ import annotations

import sqlite3
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from config.settings import (
    APP_BG,
    MUTED,
    NEON_BLUE,
    NEON_BLUE_HOVER,
    SIDEBAR,
    SIDEBAR_HOVER,
    TEXT,
    WHITE,
)
from database.database import Database
from utils.ui import app_font, configure_fast_scroll


class TaskEditor(ctk.CTkToplevel):
    """Janela para criar ou editar uma tarefa."""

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
        configure_fast_scroll(scroll)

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
