"""Módulo de extração: leitura de arquivos da camada bronze."""
from __future__ import annotations

import logging
from pathlib import Path
import pandas as pd

logger = logging.getLogger(__name__)

class Extractor:
    """Responsável por ler os arquivos fonte da camada bronze com tipagem adequada."""

    def __init__(self, bronze_dir: Path) -> None:
        self.bronze_dir = bronze_dir

    def read_csv(self, filename: str, dtypes: dict, **kwargs) -> pd.DataFrame:
        """Auxiliar para ler CSV com dtypes específicos."""
        path = self.bronze_dir / filename
        if not path.exists():
            logger.error("Arquivo não encontrado: %s", path)
            raise FileNotFoundError(f"Arquivo {filename} não encontrado na camada bronze.")
            
        logger.debug("Lendo CSV: %s", path)
        return pd.read_csv(path, dtype=dtypes, **kwargs)

    def load_atividade_economica(self, filename: str = "atividade_economica.csv") -> pd.DataFrame:

        dtypes = {
            "ID_ATIV_ECON_ESTABELECIMENTO": "string",
            "CNAE_PRINCIPAL": "string",
            "DESCRICAO_CNAE_PRINCIPAL": "string",
            "CNAE": "string",
            "NATUREZA_JURIDICA": "string",
            "PORTE_EMPRESA": "string",
            "AREA_UTILIZADA": "float64",
            "IND_SIMPLES": "string",
            "IND_MEI": "string",
            "IND_POSSUI_ALVARA": "string",
            "TIPO_UNIDADE": "string",
            "FORMA_ATUACAO": "string",
            "DESC_LOGRADOURO": "string",
            "NOME_LOGRADOURO": "string",
            "NUMERO_IMOVEL": "int64",
            "COMPLEMENTO": "string",
            "NOME_BAIRRO": "string",
            "NOME": "string",
            "NOME_FANTASIA": "string",
            "CNPJ": "string",
            "GEOMETRIA": "string"
        }
        date_cols = ["DATA_INICIO_ATIVIDADE"]
        parquet_filename = Path(filename).with_suffix(".parquet").name
        parquet_path = self.bronze_dir / parquet_filename
        if parquet_path.exists():
            logger.debug("Lendo parquet: %s", parquet_path)
            df = pd.read_parquet(parquet_path)

            for col, dtype in dtypes.items():
                if col in df.columns:
                    try:
                        df[col] = df[col].astype(dtype)
                    except Exception:
                        logger.debug("Não foi possível converter a coluna %s para %s; mantendo o tipo atual", col, dtype)
            for col in date_cols:
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col], errors="coerce")
        else:
            df = self.read_csv(
                filename,
                dtypes=dtypes,
                sep=';',
                parse_dates=date_cols
            )

        logger.info("Carregando base de atividades econômicas: %s linhas", len(df))
        return df

    def load_bus_stops(self, filename: str = "ponto_onibus.csv") -> pd.DataFrame:
        """
        Carrega a base de pontos de ônibus (~62k registros).
        """
        dtypes = {
            "ID_PONTO_ONIBUS_LINHA": "int64",
            "COD_LINHA": "string",
            "NOME_LINHA": "string",
            "NOME_SUB_LINHA": "string",
            "ORIGEM": "string",
            "IDENTIFICADOR_PONTO_ONIBUS": "int64",
            "GEOMETRIA": "string"
        }
        
        df = self.read_csv(filename, dtypes=dtypes, sep=';')
        logger.info("Carregando base de pontos de ônibus: %s linhas", len(df))
        return df

    def load_bairros(self, filename: str = "bairro_oficial.csv") -> pd.DataFrame:
        """
        Carrega a base oficial de bairros (322 registros).
        """
        dtypes = {
            "ID_BAC": "int64",
            "CODIGO": "int64",
            "TIPO": "category",
            "NOME": "string",
            "AREA_KM2": "float64", 
            "PERIMETR_M": "float64",
            "GEOMETRIA": "string"
        }
        
        df = self.read_csv(filename, dtypes=dtypes)
        logger.info("Carregando base de bairros: %s linhas", len(df))
        return df