from pyspark.sql import functions as F
from shared.settings import COLUMNS, RATINGS
from etl.src.validation import validate_columns

def clean(frame, source_hash):
    validate_columns(frame.columns)
    for name in COLUMNS:
        value = F.trim(F.regexp_replace(F.col(name), r"\s+", " "))
        frame = frame.withColumn(name, F.when(F.length(value) > 0, value))
    frame = frame.withColumn("type", F.when(F.lower("type") == "movie", "Movie")
                            .when(F.lower("type") == "tv show", "TV Show")
                            .otherwise(F.col("type")))
    frame = frame.withColumn("release_year", F.col("release_year").cast("int"))
    frame = frame.withColumn("rating", F.upper("rating"))
    frame = frame.withColumn("rating", F.when(F.col("rating").isin(sorted(RATINGS)), F.col("rating")))
    frame = frame.withColumn("date_added", F.to_date("date_added", "MMMM d, yyyy"))
    for target, source in [("genres", "listed_in"), ("countries", "country")]:
        frame = frame.withColumn(target, F.when(F.col(source).isNotNull(),
            F.array_distinct(F.transform(F.split(F.col(source), ","), lambda x: F.trim(x))))
            .otherwise(F.array().cast("array<string>")))
    frame = frame.withColumn("duration_minutes", F.when(
        (F.col("type") == "Movie") & F.col("duration").rlike(r"^[0-9]+ min$"),
        F.regexp_extract("duration", r"^([0-9]+)", 1).cast("int")))
    frame = frame.withColumn("seasons", F.when(
        (F.col("type") == "TV Show") & F.col("duration").rlike(r"^[0-9]+ Seasons?$"),
        F.regexp_extract("duration", r"^([0-9]+)", 1).cast("int")))
    for name in ["duration_minutes", "seasons"]:
        frame = frame.withColumn(name, F.when(F.col(name) > 0, F.col(name)))
    return frame.withColumn("source_sha256", F.lit(source_hash))

