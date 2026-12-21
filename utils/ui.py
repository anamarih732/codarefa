"""Fontes e recursos visuais reutilizáveis."""

import customtkinter as ctk


def app_font(size: int, weight: str | None = None, slant: str = "roman"):
    """Cria fontes aproximadamente 12% maiores para melhorar a leitura."""
    scaled_size = max(9, round(size * 1.12))
    return ctk.CTkFont(size=scaled_size, weight=weight, slant=slant)
