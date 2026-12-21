"""Janelas de gerenciamento, criação e edição de categorias."""

from __future__ import annotations

import re
import sqlite3
import tkinter as tk
from tkinter import colorchooser, messagebox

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
from utils.colors import contrast_text_color
from utils.ui import app_font, configure_fast_scroll


class CategoryEditor(ctk.CTkToplevel):
    """Janela de criação ou edição de categoria."""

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


class CategoryManager(ctk.CTkToplevel):
    """Janela de listagem e gerenciamento de categorias."""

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
        configure_fast_scroll(self.list_frame)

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
