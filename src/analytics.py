"""Módulo de analytics: criar artefatos da camada gold (tabelas e visualizações).

Este módulo consolida o notebook exploratório em um componente pronto para produção.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patheffects as path_effects
import pandas as pd
from shapely import wkt

logger = logging.getLogger(__name__)


class Analytics:
    """Cria tabelas e visualizações para a camada gold a partir do master da camada silver.

    Responsabilidades:
    - Carregar o parquet master da camada silver
    - Preparar um GeoDataFrame com CRS EPSG:31983
    - Criar duas visualizações (densidade e oportunidade) e salvá-las como PNG
    - Exportar uma cópia do master com prefixo `gold_` na pasta gold
    - Exportar duas tabelas filtradas Top-25 (densidade & oportunidade)
    """

    def __init__(self, silver_path: Path, gold_dir: Path) -> None:
        self.silver_path = Path(silver_path)
        self.gold_dir = Path(gold_dir)
        self.gold_dir.mkdir(parents=True, exist_ok=True)

    def load_silver(self) -> pd.DataFrame:
        """Carrega o parquet master da camada silver para um DataFrame pandas."""
        logger.info("Carregando master da camada silver: %s", self.silver_path)
        df = pd.read_parquet(self.silver_path)
        return df

    def prepare_gdf(self, df: pd.DataFrame) -> gpd.GeoDataFrame:
        """Convert WKT geometry column to GeoDataFrame and compute helper columns."""
        df = df.copy()

        # Recreate a human-readable BAIRRO column similar to the notebook
        if "TIPO" in df.columns and "NOME" in df.columns:
            df["BAIRRO"] = df["TIPO"].astype(str).str.strip() + " " + df["NOME"].astype(str).str.strip()
        else:
            # Fallback to using NOME
            df["BAIRRO"] = df.get("NOME", pd.Series(["" for _ in range(len(df))], index=df.index))

        # Convert GEOMETRIA WKT to geometry
        if "GEOMETRIA" in df.columns:
            try:
                df["GEOMETRIA"] = df["GEOMETRIA"].apply(wkt.loads)
            except Exception:
                logger.exception("Falha ao converter GEOMETRIA WKT para geometria; verifique se o WKT é válido.")
                raise
        else:
            logger.error("Coluna GEOMETRIA não encontrada no master da camada silver.")
            raise KeyError("Coluna GEOMETRIA não encontrada no master da camada silver.")

        gdf = gpd.GeoDataFrame(df, geometry="GEOMETRIA", crs="EPSG:31983")
        return gdf

    def save_gold_master(self, df: pd.DataFrame) -> Path:
        """Salva uma cópia do master da camada silver na pasta gold com prefixo `gold_`."""
        out = self.gold_dir / f"gold_{self.silver_path.name}"
        df.to_parquet(out, index=False)
        logger.info("Salvou cópia do master na camada gold em %s", out)
        return out

    def top_n(self, gdf: gpd.GeoDataFrame, column: str, n: int = 25) -> gpd.GeoDataFrame:
        """Return top N rows by the specified numeric column."""
        return gdf.nlargest(n, column).copy()

    def plot_map(self, gdf: gpd.GeoDataFrame, column: str, out_name: str, title: str, cmap: str = "RdPu") -> Path:
        """Create and save a choropleth map to the gold directory."""
        fig, ax = plt.subplots(1, 1, figsize=(20, 14))

        # Try to use NaturalBreaks if available for a nicer map; fallback otherwise
        plot_kwargs = dict(column=column, ax=ax, legend=True, cmap=cmap, edgecolor="lightgrey", linewidth=0.4)
        try:
            gdf.plot(scheme="NaturalBreaks", k=5, **plot_kwargs)
        except Exception:
            logger.debug("NaturalBreaks indisponível, usando plot padrão para a coluna=%s", column)
            gdf.plot(**plot_kwargs)

        ax.set_title(title, fontsize=18, fontweight="bold")
        ax.set_axis_off()

        out_path = self.gold_dir / out_name
        plt.tight_layout()
        plt.savefig(out_path, dpi=300, bbox_inches="tight")
        plt.close(fig)

        logger.info("Salvou mapa em %s", out_path)
        return out_path

    def save_table(self, df: pd.DataFrame, name: str) -> Path:
        """Save a table to the gold folder as parquet.

        Uses parquet for efficient columnar storage in the gold layer.
        """
        out_path = self.gold_dir / name
        df.to_parquet(out_path, index=False)
        logger.info("Saved table to %s", out_path)
        return out_path
        fig, ax = plt.subplots(1, 1, figsize=(20, 14))

        plot_kwargs = dict(column=column, ax=ax, legend=True, cmap=cmap, edgecolor="lightgrey", linewidth=0.4)
        try:
            gdf.plot(scheme="NaturalBreaks", k=5, **plot_kwargs)
        except Exception:
            gdf.plot(**plot_kwargs)

        # 1) Add numbered labels for top_gdf
        for idx, row in top_gdf.iterrows():
            try:
                if label_method == "centroid":
                    point = row["GEOMETRIA"].centroid
                else:
                    point = row["GEOMETRIA"].representative_point()
            except Exception:
                # Fallback to centroid if representative_point fails
                point = row["GEOMETRIA"].centroid

            ax.text(
                point.x,
                point.y,
                str(int(row.get("ranking", idx + 1))),
                fontsize=fontsize,
                fontweight="bold",
                color="black",
                ha="center",
                va="center",
                path_effects=[path_effects.withStroke(linewidth=2, foreground="white")],
            )

        # 2) Build textual legend as in notebook
        header = f"{'RK':<4} {'BAIRRO':<25} | {header_label:<9}\n"
        legenda_texto = f"TOP {len(top_gdf)} BAIRROS - {header_label}\n" + "=" * 48 + "\n" + header + "-" * 48 + "\n"

        for idx, row in top_gdf.iterrows():
            nome_bairro = str(row.get("BAIRRO", ""))[:25].strip()
            score_val = row.get(column, 0.0)
            legenda_texto += f"{int(row.get('ranking', idx+1)):02d}. {nome_bairro:<25} | {score_val:>8.2f}\n"

        plt.figtext(
            0.76,
            0.5,
            legenda_texto,
            fontsize=11,
            family="monospace",
            va="center",
            bbox=dict(boxstyle="round,pad=0.8", facecolor="#F8F9F9", edgecolor="#D5DBDB", alpha=0.9),
        )

        plt.subplots_adjust(right=0.72, left=0.05)

        ax.set_title(title, fontsize=18, fontweight="bold")
        ax.set_axis_off()

        out_path = self.gold_dir / out_name
        plt.tight_layout()
        plt.savefig(out_path, dpi=300, bbox_inches="tight")
        plt.close(fig)

        logger.info("Saved top map with subtitles to %s", out_path)
        return out_path

    def save_table(self, df: pd.DataFrame, name: str) -> Path:
        """Salva uma tabela na pasta gold em formato parquet.

        Usa parquet para armazenamento columnar eficiente na camada gold.
        """
        out_path = self.gold_dir / name
        df.to_parquet(out_path, index=False)
        logger.info("Salvou tabela em %s", out_path)
        return out_path

    def run(self) -> None:
        """Executa o fluxo de analytics e produz artefatos na camada gold."""
        df = self.load_silver()
        gdf = self.prepare_gdf(df)

        # Salva cópia do master na camada gold
        self.save_gold_master(df)

        # Top 25 por urban_density_score
        top25_density = self.top_n(gdf, "urban_density_score", 25)
        top25_density["ranking"] = range(1, len(top25_density) + 1)
        self.save_table(top25_density.drop(columns=["geometry"], errors="ignore"), "gold_top25_density.parquet")

        # Top 25 por urban_opportunity_score
        top25_opportunity = self.top_n(gdf, "urban_opportunity_score", 25)
        top25_opportunity["ranking"] = range(1, len(top25_opportunity) + 1)
        self.save_table(top25_opportunity.drop(columns=["geometry"], errors="ignore"), "gold_top25_opportunity.parquet")

        # Plots com legendas e rótulos de ranking
        self.plot_top_map(
            gdf,
            top25_density,
            "urban_density_score",
            "p_density.png",
            "Mapa de Densidade Urbana - Top 25 Bairros",
            header_label="DENSIDADE",
            cmap="RdPu",
            label_method="representative",
            fontsize=8,
        )

        self.plot_top_map(
            gdf,
            top25_opportunity,
            "urban_opportunity_score",
            "p_opportunity.png",
            "Mapa de Oportunidade Urbana - Top 25 Bairros",
            header_label="SCORE",
            cmap="YlOrRd",
            label_method="centroid",
            fontsize=9,
        )

        logger.info("Analytics concluído. Artefatos da camada gold gravados em %s", self.gold_dir)
