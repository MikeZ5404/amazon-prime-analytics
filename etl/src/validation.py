from shared.settings import COLUMNS

def validate_columns(columns):
    missing = set(COLUMNS) - set(columns)
    if missing:
        raise ValueError(f"Columnas obligatorias ausentes: {sorted(missing)}")

def valid_condition():
    from pyspark.sql import functions as F
    return (F.col("show_id").rlike(r"^s[0-9]+$") &
            F.col("title").isNotNull() &
            F.col("type").isin("Movie", "TV Show") &
            F.col("release_year").between(1888, 2026))

