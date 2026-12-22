
"""Caminhos do aplicativo e do banco de dados."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def get_database_path() -> Path:
    """Retorna o caminho gravável do SQLite."""

    # Durante o desenvolvimento, utiliza o banco na raiz do projeto.
    if not getattr(sys, "frozen", False):
        return Path(__file__).resolve().parents[1] / "codarefa.db"

    # Quando executado como .exe, utiliza uma pasta permanente.
    local_app_data = os.environ.get("LOCALAPPDATA")

    if local_app_data:
        data_dir = Path(local_app_data) / "Codarefa"
    else:
        data_dir = Path.home() / "AppData" / "Local" / "Codarefa"

    data_dir.mkdir(parents=True, exist_ok=True)

    database_path = data_dir / "codarefa.db"

    # Copia o banco inicial somente na primeira execução.
    if not database_path.exists():

        bundle_dir = Path(
            getattr(
                sys,
                "_MEIPASS",
                Path(sys.executable).resolve().parent
            )
        )

        bundled_database = bundle_dir / "codarefa.db"

        # Também procura ao lado do executável.
        if not bundled_database.is_file():
            bundled_database = (
                Path(sys.executable).resolve().parent / "codarefa.db"
            )

        if bundled_database.is_file():
            shutil.copy2(bundled_database, database_path)

    return database_path

def get_asset_path(filename: str) -> Path:
    if getattr(sys, "frozen", False):
        base_dir = Path(sys._MEIPASS)
    else:
        base_dir = Path(__file__).resolve().parents[1]

    return base_dir / "assets" / filename