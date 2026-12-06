CREATE DATABASE IF NOT EXISTS amazon_prime_analytics;
USE amazon_prime_analytics;
CREATE EXTERNAL TABLE IF NOT EXISTS catalog (
 show_id STRING, type STRING, title STRING, director STRING, `cast` STRING,
 country STRING, date_added DATE, release_year INT, rating STRING, duration STRING,
 listed_in STRING, description STRING, genres ARRAY<STRING>, countries ARRAY<STRING>,
 duration_minutes INT, seasons INT, source_sha256 STRING
) STORED AS PARQUET LOCATION 'hdfs://namenode:9000/amazon-prime/processed/catalog';
-- 1: Títulos únicos
SELECT count(DISTINCT show_id) AS total FROM catalog;
-- 2: Tipos
SELECT type,count(*) AS total FROM catalog GROUP BY type;
-- 3: Año de lanzamiento, no demanda
SELECT release_year,count(*) AS total FROM catalog GROUP BY release_year ORDER BY release_year;
-- 4: Relaciones título-género
SELECT genre,count(DISTINCT show_id) AS total FROM catalog LATERAL VIEW explode(genres) g AS genre GROUP BY genre ORDER BY total DESC;
-- 5: Clasificación
SELECT coalesce(rating,'Desconocido') AS rating,count(*) AS total FROM catalog GROUP BY rating ORDER BY total DESC;
-- 6: Relaciones título-país
SELECT country_name,count(DISTINCT show_id) AS total FROM catalog LATERAL VIEW explode(countries) c AS country_name GROUP BY country_name ORDER BY total DESC;
-- 7: Duración de películas
SELECT avg(duration_minutes) AS average_minutes FROM catalog WHERE type='Movie';
-- 8: Temporadas
SELECT seasons,count(*) AS total FROM catalog WHERE type='TV Show' GROUP BY seasons ORDER BY seasons;
-- 9: Tipo y clasificación
SELECT type,rating,count(*) AS total FROM catalog GROUP BY type,rating;
-- 10: Información desconocida
SELECT sum(CASE WHEN rating IS NULL THEN 1 ELSE 0 END) AS unknown_rating,
 sum(CASE WHEN country IS NULL THEN 1 ELSE 0 END) AS unknown_country,
 sum(CASE WHEN director IS NULL THEN 1 ELSE 0 END) AS unknown_director,
 sum(CASE WHEN date_added IS NULL THEN 1 ELSE 0 END) AS unknown_date FROM catalog;

