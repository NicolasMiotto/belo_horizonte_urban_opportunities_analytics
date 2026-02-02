"""Módulo de transformações: regras de negócio, junções e cálculo de métricas urbanas."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely import wkt

logger = logging.getLogger(__name__)

class Transformer:
    """Contém lógica de transformação e métricas urbanas para o projeto BH Rising."""

    def __init__(self) -> None:
        pass

    def _standardize_strings(self, series: pd.Series) -> pd.Series:
        """Helper para garantir que as chaves de join sejam comparáveis."""
        return series.astype(str).str.strip().str.upper()

    def _perform_spatial_join(
            self,
            df_onibus: pd.DataFrame,
            df_bairros: pd.DataFrame
    ) -> pd.DataFrame:
        """Mapear pontos de ônibus para bairros utilizando geometria em WKT.

        - Converte `GEOMETRIA` (WKT) em objetos geométricos
        - Ajusta o CRS para EPSG:31983 em ambos GeoDataFrames
        - Realiza junção espacial (left, predicate='within') para identificar o bairro que contém cada ponto
        - Garante que o resultado contenha a coluna `NOME_BAIRRO` mapeada a partir de `NOME`
        - Remove colunas geométricas auxiliares e retorna um DataFrame pandas
        """
        logger.debug("Realizando junção espacial entre pontos de ônibus e bairros.")
        # Validate geometry availability
        if "GEOMETRIA" not in df_onibus.columns or "GEOMETRIA" not in df_bairros.columns:
            logger.error("Coluna GEOMETRIA ausente em pontos de ônibus ou bairros para junção espacial.")
            return df_onibus

        try:
            # Convert WKT strings to geometry
            gdf_onibus = gpd.GeoDataFrame(
                df_onibus.copy(),
                geometry=df_onibus["GEOMETRIA"].apply(wkt.loads),
                crs="EPSG:31983",
            )
            gdf_bairros = gpd.GeoDataFrame(
                df_bairros.copy(),
                geometry=df_bairros["GEOMETRIA"].apply(wkt.loads),
                crs="EPSG:31983",
            )
        except Exception:
            logger.exception("Falha ao converter WKT para geometria para junção espacial.")
            raise

        # Ensure both GeoDataFrames share the same CRS
        if gdf_onibus.crs != gdf_bairros.crs:
            gdf_onibus = gdf_onibus.to_crs(gdf_bairros.crs)

        # Spatial join: find the polygon that contains each point
        joined = gpd.sjoin(gdf_onibus, gdf_bairros[["NOME", "geometry"]], how="left", predicate="within")

        # Map neighborhood name and drop geometry/index columns
        joined = joined.rename(columns={"NOME": "NOME_BAIRRO"})
        for col in ["geometry", "index_right"]:
            if col in joined.columns:
                joined = joined.drop(columns=[col])

        return pd.DataFrame(joined)

    def process_urban_master_table(
        self, 
        df_empresas: pd.DataFrame, 
        df_onibus: pd.DataFrame, 
        df_bairros: pd.DataFrame,
        silver_dir: Optional[Path] = None,
    ) -> pd.DataFrame:
        """Cria a One Big Table (OBT) agregando métricas econômicas e de transporte por Bairro Oficial."""
        logger.info("Iniciando processamento da tabela master da camada silver...")

        # 1. Padronização das chaves de Join (Crucial para Engenharia de Dados)
        # Usamos o nome oficial da tabela de bairros como âncora
        df_bairros["NOME_JOIN"] = self._standardize_strings(df_bairros["NOME"])
        df_empresas["NOME_BAIRRO_JOIN"] = self._standardize_strings(df_empresas["NOME_BAIRRO"])
        
        # Para pontos de ônibus, o bairro geralmente precisa ser extraído ou inferido.
        if "NOME_BAIRRO" not in df_onibus.columns:
            df_onibus = self._perform_spatial_join(df_onibus, df_bairros)
        df_onibus["NOME_BAIRRO_JOIN"] = self._standardize_strings(df_onibus["NOME_BAIRRO"])
    
        # 2. Agregação de Empresas
        logger.debug("Agregando base de atividades econômicas...")
        emp_agg = df_empresas.groupby("NOME_BAIRRO_JOIN").agg(
            total_empresas=("ID_ATIV_ECON_ESTABELECIMENTO", "count"),
            empresas_mei=("IND_MEI", lambda x: (x.str.upper() == "S").sum()),
            area_utilizada_total=("AREA_UTILIZADA", "sum")
        )

        # 3. Agregação de Pontos de Ônibus
        logger.debug("Agregando base de transporte...")
        bus_agg = df_onibus.groupby("NOME_BAIRRO_JOIN").size().rename("total_pontos_onibus")

        # 4. Join na Tabela Oficial de Bairros (Garantindo integridade territorial)
        # Usamos 'left' para manter bairros mesmo que não tenham empresas/ônibus registrados
        silver_df = df_bairros.merge(
            emp_agg, left_on="NOME_JOIN", right_index=True, how="left"
        ).merge(
            bus_agg, left_on="NOME_JOIN", right_index=True, how="left"
        )

        # 5. Tratamento de Nulos pós-join e Conversão de Tipos
        fill_cols = ["total_empresas", "empresas_mei", "area_utilizada_total", "total_pontos_onibus"]
        silver_df[fill_cols] = silver_df[fill_cols].fillna(0)
        
        # Transformação para Inteiro (conforme solicitado)
        silver_df["total_empresas"] = silver_df["total_empresas"].astype(int)
        silver_df["total_pontos_onibus"] = silver_df["total_pontos_onibus"].astype(int)
        silver_df["empresas_mei"] = silver_df["empresas_mei"].astype(int) # Boa prática manter consistência

        # 6. Cálculo de Métricas de Negócio (Insights Urbanos)
        silver_df = self._calculate_metrics(silver_df)

        # Limpeza de colunas temporárias de auxílio ao join
        silver_df = silver_df.drop(columns=["NOME_JOIN"])

        try:
            # Use provided silver_dir (from main config) or infer the standard project path
            if silver_dir is None:
                inferred_dir = Path(__file__).resolve().parent.parent / "data" / "silver"
            else:
                inferred_dir = Path(silver_dir)

            # Do not create new directories here; respect existing project layout
            if not inferred_dir.exists():
                logger.error(
                    "Diretório silver %s não existe. Ignorando salvamento para evitar criar novos diretórios.",
                    inferred_dir,
                )
            else:
                out_path = inferred_dir / "silver_urban_master.parquet"
                silver_df.to_parquet(out_path, index=False)
                logger.info("Salvou tabela master da camada silver em %s", out_path)
        except Exception:
            logger.exception("Falha ao salvar a tabela master da camada silver em %s", inferred_dir)

        logger.info("Camada Silver processada com sucesso: %s bairros mapeados.", len(silver_df))
        
        return silver_df

    def _calculate_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calcula densidades e scores de oportunidade."""
        df = df.copy()
        
        # Evitar divisão por zero usando replace
        area = df["AREA_KM2"].replace(0, np.nan)
        
        # Densidades
        df["empresas_por_km2"] = df["total_empresas"] / area
        df["pontos_por_km2"] = df["total_pontos_onibus"] / area
        
        # Urban Opportunity Score: Onde o transporte é alto mas o comércio é baixo?
        with np.errstate(divide="ignore", invalid="ignore"):
            df["urban_opportunity_score"] = (
                df["total_pontos_onibus"] / (df["total_empresas"] + 1)
            )

        # Urban Density Score: Indicador de Hub Urbano (Alto Comércio E Alto Transporte)
        # Usamos a média geométrica das densidades para balancear os dois fatores.
        # sqrt(Empresas/km2 * Pontos/km2)
        df["urban_density_score"] = np.sqrt(df["empresas_por_km2"] * df["pontos_por_km2"])

        # Arredondamento final (2 casas decimais)
        cols_to_round = [
            "empresas_por_km2", 
            "pontos_por_km2", 
            "urban_opportunity_score",
            "urban_density_score"
        ]
        df[cols_to_round] = df[cols_to_round].round(2)

        return df