"""Checagens de Qualidade de Dados: validação de esquema e verificação de nulos."""
from __future__ import annotations

import logging
from typing import Dict, Type

import pandas as pd

logger = logging.getLogger(__name__)


class DataQualityError(Exception):
    pass


class QualityChecker:
    """Checagens simples de qualidade para DataFrames."""

    def __init__(self) -> None:
        pass

    def null_checks(self, df: pd.DataFrame, threshold: float = 0.5) -> Dict[str, float]:
        """Retorna colunas com proporção de nulos maior que o limiar.

        Retorna um dicionário coluna -> proporção_de_nulos.
        """
        null_ratios = df.isnull().mean()
        problematic = null_ratios[null_ratios > threshold].to_dict()
        if problematic:
            logger.warning("Colunas com alta proporção de nulos: %s", problematic)
        else:
            logger.debug("Nenhuma coluna excede o limiar de nulos: %s", threshold)
        return problematic
