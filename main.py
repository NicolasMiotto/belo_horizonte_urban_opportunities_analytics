"""Orquestrador principal do pipeline ETL do BH Rising Analytics."""
from __future__ import annotations

import logging
import sys
from pathlib import Path
from datetime import date
from typing import Dict, Optional

from src.read import Extractor
from src.load import Loader
from src.quality import DataQualityError, QualityChecker
from src.transform import Transformer
from src.analytics import Analytics


def configure_logging(log_dir: Optional[Path] = None) -> None:
    """Configure logging handlers.

    - Console handler for stdout
    - File handler that appends to a dated logfile `bh_rising_YYYY-MM-DD.log`
      (ensuring one file per day even if run multiple times)
    """
    root = logging.getLogger()

    # Remove existing handlers to keep idempotent
    if root.handlers:
        for h in list(root.handlers):
            root.removeHandler(h)

    root.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(formatter)
    root.addHandler(ch)

    # File handler (one file per day)
    if log_dir is None:
        log_dir = Path(__file__).resolve().parent / "logs"
    else:
        log_dir = Path(log_dir)

    log_dir.mkdir(parents=True, exist_ok=True)
    logfile = log_dir / f"bh_rising_{date.today().isoformat()}.log"

    fh = logging.FileHandler(logfile, mode="a", encoding="utf-8")
    fh.setLevel(logging.INFO)
    fh.setFormatter(formatter)
    root.addHandler(fh)


def main(config: Dict[str, Path]) -> int:
    logger = logging.getLogger("bh-analytics.main")
    logger.info("Iniciando pipeline ETL do BH Rising Analytics")

    reader = Extractor(bronze_dir=config["bronze"])
    qc = QualityChecker()
    transformer = Transformer()
    loader = Loader(gold_dir=config["gold"])

    try:
        # Reading initial data
        atividade_economica = reader.load_atividade_economica("atividade_economica.csv")
        bairro_oficial = reader.load_bairros("bairro_oficial.csv")
        ponto_onibus = reader.load_bus_stops("ponto_onibus.csv")

        # Quality checks
        qc.null_checks(atividade_economica)
        qc.null_checks(ponto_onibus)
        qc.null_checks(bairro_oficial)

        # Transform
        opportunities = transformer.process_urban_master_table(
            atividade_economica, ponto_onibus, bairro_oficial, silver_dir=config["silver"]
        )

        # Analytics: produce gold artifacts (maps, top25 tables and loads gold copy)
        try:
            analytics = Analytics(silver_path=config["silver"] / "silver_urban_master.parquet", gold_dir=config["gold"])
            analytics.run()
        except Exception:
            logger.exception("Analytics processing failed")

        return 0

    except DataQualityError as e:
        logger.error("Verificação de qualidade de dados falhou: %s", e)
        return 2
    except Exception:
        logger.exception("Exceção não tratada durante o ETL")
        return 1


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    configure_logging(base / "logs")
    config = {
        "bronze": base / "data" / "bronze",
        "silver": base / "data" / "silver",
        "gold": base / "data" / "gold",
    }
    sys.exit(main(config))
