"""Tema, cores e configurações do aplicativo Codarefa."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "codarefa.db"

APP_TITLE = "Codarefa | Lista de tarefas"
APP_GEOMETRY = "1160x780"
APP_MIN_SIZE = (900, 650)

APPEARANCE_MODE = "light"
COLOR_THEME = "blue"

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
