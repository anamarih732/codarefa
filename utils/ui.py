"""Fontes e recursos visuais reutilizáveis."""

import tkinter as tk

import customtkinter as ctk

_FONT_CACHE: dict[tuple[int, int, str | None, str], ctk.CTkFont] = {}


def app_font(size: int, weight: str | None = None, slant: str = "roman"):
    """Cria e reutiliza fontes aproximadamente 12% maiores para melhorar a leitura."""
    scaled_size = max(9, round(size * 1.12))
    root_id = id(tk._default_root) if tk._default_root is not None else 0
    if _FONT_CACHE and next(iter(_FONT_CACHE))[0] != root_id:
        _FONT_CACHE.clear()
    key = (root_id, scaled_size, weight, slant)
    font = _FONT_CACHE.get(key)
    if font is None:
        font = ctk.CTkFont(size=scaled_size, weight=weight, slant=slant)
        _FONT_CACHE[key] = font
    return font


def configure_fast_scroll(
    scrollable_frame: ctk.CTkScrollableFrame, pixels_per_unit: int = 4
) -> None:
    """Aumenta o deslocamento por passo de rolagem em CTkScrollableFrame."""
    canvas = getattr(scrollable_frame, "_parent_canvas", None)
    if canvas is not None:
        canvas.configure(yscrollincrement=pixels_per_unit)
