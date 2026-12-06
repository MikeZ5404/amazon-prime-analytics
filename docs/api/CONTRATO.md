# API y diccionario
La documentación ejecutable se expone en /docs y /openapi.json. /health certifica que el proceso responde e informa por separado PostgreSQL y modelo; /ready devuelve 503 hasta que ambos están disponibles.

| Ruta | Uso |
|---|---|
| GET /api/v1/contents | page, page_size (1–100), q, type, genre, year, rating, country, sort, order |
| GET /api/v1/contents/{show_id} | Detalle o 404 |
| GET /api/v1/filters | Valores reales disponibles |
| GET /api/v1/analytics/summary | total, movies, series, genres, ratings |
| GET /api/v1/analytics/{dimension} | types, years, genres, countries, ratings |
| GET /api/v1/analytics/duration | Promedio, extremos, desconocidos y temporadas |
| POST /api/v1/predict | type, release_year, listed_in, description |
| GET /api/v1/model/info | Versión, algoritmo, procedencia y particiones |
| GET /api/v1/model/metrics | Métricas de prueba y línea base |
| GET /api/v1/pipeline/status | Última publicación y métricas del ETL |

La respuesta de predicción contiene rating, model_version, notice y probabilities cuando el pipeline proporciona predict_proba. Se validan tipo, año 1888–2026, géneros y longitud de descripción. Se rechazan propiedades extra para impedir introducir rating como predictor. Las probabilidades son salidas estimadas del modelo, sin garantía de calibración.

Los campos originales son show_id (clave), type (Movie/TV Show), title, director, cast (se expone como cast_members), country, date_added, release_year, rating, duration, listed_in y description. rating es categoría de audiencia. duration puede expresar minutos o temporadas; no deben mezclarse.

La transformación añade genres y countries como arreglos sin duplicados, duration_minutes y seasons como enteros independientes, y source_sha256 para relacionar cada fila con la fuente. PostgreSQL normaliza arreglos en tablas de relación. Los desconocidos se almacenan como NULL o arreglos vacíos; no se inventan países, fechas o etiquetas.

