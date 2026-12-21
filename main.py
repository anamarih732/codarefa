"""Inicialização do aplicativo Codarefa."""

from __future__ import annotations

import customtkinter as ctk

from config.settings import APPEARANCE_MODE, COLOR_THEME
from views.main_window import CodarefaApp


def main():
    ctk.set_appearance_mode(APPEARANCE_MODE)
    ctk.set_default_color_theme(COLOR_THEME)
    app = CodarefaApp()
    app.mainloop()


if __name__ == "__main__":
    main()
