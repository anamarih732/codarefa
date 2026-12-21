"""Janelas de gerenciamento, criação e edição de projetos."""

from __future__ import annotations

import sqlite3
from tkinter import messagebox

import customtkinter as ctk

from config.settings import (
    APP_BG,
    BORDER,
    MUTED,
    NEON_BLUE,
    NEON_BLUE_HOVER,
    SOFT_BLUE,
    TEXT,
    WHITE,
)
from database.database import Database
from utils.ui import app_font, configure_fast_scroll


class ProjectEditor(ctk.CTkToplevel):
    """Janela de criação ou edição de projeto."""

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


class ProjectManager(ctk.CTkToplevel):
    """Janela de listagem e gerenciamento de projetos."""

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
        configure_fast_scroll(self.list_frame)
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
