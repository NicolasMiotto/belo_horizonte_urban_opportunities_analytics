"""Módulo de carga: salvar dados e visualizações na camada gold."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

logger = logging.getLogger(__name__)


class Loader:
    """Exporta DataFrames e cria visualizações para a camada gold."""

    def __init__(self, gold_dir: Path) -> None:
        self.gold_dir = gold_dir
        self.gold_dir.mkdir(parents=True, exist_ok=True)

    def save_df_to_csv(self, df: pd.DataFrame, filename: str) -> Path:
        path = self.gold_dir / filename
        df.to_csv(path, index=False)
        logger.info("Salvou DataFrame em %s", path)
        return path
    

