import os
from pathlib import Path

ROOT = Path(os.getenv("PROJECT_ROOT", Path(__file__).resolve().parents[1]))
RAW = ROOT / "data/raw/amazon_prime_titles.csv"
PROCESSED = ROOT / "data/processed"
ARTIFACTS = ROOT / "machine-learning/artifacts"
DATABASE_URL = os.getenv("DATABASE_URL")
APPROVED_DOC = ROOT / "docs/informe/base/Capitulos_1_y_2_aprobados.docx"
REPORT_DOC = ROOT / "docs/informe/Informe_Amazon_Prime.docx"
REPORT_PDF = REPORT_DOC.with_suffix(".pdf")
HDFS = os.getenv("HDFS_URL", "hdfs://namenode:9000")
WEBHDFS = os.getenv("WEBHDFS_URL", "http://namenode:9870")
COLUMNS = ["show_id", "type", "title", "director", "cast", "country", "date_added",
           "release_year", "rating", "duration", "listed_in", "description"]
RATINGS = {"ALL", "ALL_AGES", "G", "PG", "PG-13", "R", "NC-17", "NR", "UNRATED",
           "NOT_RATE", "TV-Y", "TV-Y7", "TV-Y7-FV", "TV-G", "TV-PG", "TV-14", "TV-MA",
           "7+", "13+", "16+", "18+", "AGES_16_", "AGES_18_", "TV-NR"}

