"""Utilitários para manipulação e cálculo de contraste de cores."""

from config.settings import NEON_BLUE, TEXT, WHITE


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
