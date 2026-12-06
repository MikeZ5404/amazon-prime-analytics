# Matriz de trazabilidad de Amazon Prime Analytics

Esta revisión es documental: relaciona el alcance aprobado con código y evidencias ya existentes. No certifica que los servicios estén activos ahora ni sustituye una nueva ejecución. Los enunciados OE1–OE7 se transcriben sin cambios del capítulo 1.

## Objetivos, requisitos y aceptación

| Objetivo específico | Requerimiento | Implementación | Criterio de aceptación | Evidencia | Estado documentado |
|---|---|---|---|---|---|
| OE1. Diseñar la arquitectura del sistema mediante el Modelo C4, definiendo sus usuarios, contenedores, componentes e interacciones. | RF01, RNF01 | Diagramas C4 y módulos separados | Diagramas representan actores, componentes y conexiones implementadas. | docs/architecture/c4.mmd; docs/architecture/containers.mmd; docs/architecture/components.mmd | Documentado; diagramas y código disponibles. |
| OE2. Configurar una infraestructura de servicios contenerizados con Docker y desplegar el prototipo mediante Kubernetes y Minikube. | RNF02, RNF03 | Compose por perfiles y Minikube con almacenamiento propio | Flujo integral registrado; persistencia e independencia comprobadas en las ejecuciones guardadas. | evidence/02-docker/build.log; evidence/13-kubernetes/acceptance.json; evidence/13-kubernetes/playwright.json | Verificado en evidencias de ambos entornos; despliegue local. |
| OE3. Construir un pipeline ETL con Python y Apache Spark para validar, limpiar, transformar y almacenar los datos en formato Parquet. | RF02, RF03, RF04, RF05 | Ingesta, limpieza PySpark, Parquet y carga idempotente | 9.668 procesados, cero rechazados; dos cargas sin duplicar IDs; tres pruebas Spark correctas. | evidence/04-spark-etl/run-1.log; evidence/04-spark-etl/run-2.log; data/processed/etl_metrics.json; evidence/14-testing/spark-unit.xml | Verificado en reportes existentes. |
| OE4. Implementar el almacenamiento distribuido con HDFS y consultas analíticas con Hive, complementados por PostgreSQL para servir los datos del sistema. | RF06, RF07, RF08 | HDFS, tabla externa Hive y catálogo relacional normalizado | Fuente identificada por hash; diez consultas analíticas y conteos/persistencia PostgreSQL documentados. | evidence/03-hdfs/files.log; evidence/05-hive/results.json; evidence/07-postgresql/consistency.log; evidence/07-postgresql/persistence.log | Verificado documentalmente; HDFS tiene un DataNode y replicación 1. |
| OE5. Desarrollar y evaluar un modelo de clasificación supervisada que estime la categoría de audiencia de un contenido a partir de sus metadatos. | RF09, RNF04 | TF-IDF y regresión logística; inferencia con versión/hash | Prueba reservada de 1.814 casos; F1 macro 29,80 % frente a Dummy 2,06 %; separación comprobada. | evidence/09-machine-learning/metrics.json; evidence/09-machine-learning/split-verification.json; evidence/11-fastapi/prediction.json | Evaluado; rendimiento moderado, sin uso oficial. |
| OE6. Integrar una API REST en Python, un dashboard web interactivo y flujos automatizados en Apache Airflow, aplicando prácticas de MLOps. | RF10, RF11, RF12, RF13, RNF07, RNF08, RNF09 | FastAPI, seis módulos React, dos DAGs y MLflow | Tres ejecuciones exitosas por entorno; API/navegador verificados y recuperación con diez predicciones idénticas. | evidence/08-airflow/success.json; evidence/10-mlflow/recovery.json; evidence/14-testing/playwright.json; evidence/13-kubernetes/acceptance.json | Verificado en evidencias; interfaces no simultáneas por defecto. |
| OE7. Evaluar el prototipo mediante pruebas funcionales, tiempos de ejecución ETL, tamaño de almacenamiento y métricas del modelo predictivo. | RNF05, RNF06, RNF10, RNF11 | Pruebas, tiempos ETL, tamaños y mediciones API/formatos | 20 unitarias, 3 Spark, 4 integración, 1 Vitest; dos casos de navegador ejecutados en cada entorno; mediciones con condiciones. | evidence/14-testing/unit.xml; evidence/14-testing/integration.xml; evidence/14-testing/vitest.xml; evidence/15-performance/api.json; evidence/15-performance/storage_queries.json | Evaluado; no demuestra mejora >60 % frente a una arquitectura relacional. |

## Requerimientos funcionales

Los códigos son los mismos del apartado 3.2 del informe. Cada código tiene una única definición; puede citarse en varias evidencias.

| Código | Nombre | Descripción | Criterio de aceptación | Objetivo | Evidencia |
|---|---|---|---|---|---|
| RF01 | Actores y flujos C4 | Representar analista, administrador, módulos y conexiones reales. | Contexto, contenedores y componentes corresponden a las rutas de datos implementadas. | OE1 | docs/architecture/c4.mmd; docs/architecture/containers.mmd; docs/architecture/components.mmd |
| RF02 | Validación del esquema | Comprobar las 12 columnas de la fuente y las condiciones mínimas de cada registro. | El ETL identifica la fuente por SHA-256 y valida columnas antes de publicar. | OE3 | etl/src/validation.py; etl/src/ingestion.py; evidence/14-testing/unit.xml |
| RF03 | Limpieza y transformación | Normalizar textos, fechas, clasificaciones y duración; separar géneros y países. | Los desconocidos no se inventan; las expresiones PySpark generan los campos derivados. | OE3 | etl/src/cleaning.py; evidence/14-testing/spark-unit.xml |
| RF04 | Carga idempotente | Reemplazar la instantánea del catálogo sin duplicar identificadores. | Dos cargas conservan 9.668 IDs únicos; el historial de ejecuciones puede crecer. | OE3 | evidence/04-spark-etl/run-1.log; evidence/04-spark-etl/run-2.log; evidence/07-postgresql/consistency.log |
| RF05 | Exportación Parquet | Guardar el resultado distribuido y una exportación escalar CSV/Parquet equivalente. | HDFS contiene Parquet procesado y la exportación conserva 9.668 filas. | OE3 | data/processed/catalog.parquet; data/processed/etl_metrics.json; evidence/03-hdfs/files.log |
| RF06 | Ingesta y conservación de la fuente | Copiar el CSV original a HDFS sin modificar el archivo canónico. | El hash de la fuente coincide con el declarado y existe su copia en /amazon-prime/raw. | OE4 | data/metadata/source.json; evidence/03-hdfs/ingestion.log; evidence/03-hdfs/files.log |
| RF07 | Consultas distribuidas | Consultar el catálogo mediante Spark SQL y diez consultas analíticas Hive. | Se conservan consultas, resultados y condiciones; Hive lee Parquet externo en HDFS. | OE4 | etl/src/pipeline.py; infrastructure/hive/queries/catalog.sql; evidence/05-hive/results.json; evidence/15-performance/storage_queries.json |
| RF08 | Catálogo relacional normalizado | Publicar contenidos, géneros, países y relaciones en PostgreSQL. | La publicación transaccional conserva conteos, claves y relaciones sin duplicados. | OE4 | infrastructure/postgres/init/catalog.sql; etl/src/loading.py; evidence/07-postgresql/persistence.log |
| RF09 | Entrenamiento e inferencia | Comparar Dummy y regresión logística, evaluar y estimar rating con el pipeline publicado. | La API devuelve categoría, versión, aviso y probabilidades; las métricas proceden de prueba reservada. | OE5 | machine-learning/src/train.py; evidence/09-machine-learning/metrics.json; evidence/11-fastapi/prediction.json |
| RF10 | Consulta y filtrado del catálogo | Buscar por título y combinar tipo, género, año, clasificación y país, con paginación y detalle. | La API y el navegador muestran resultados reales, estados vacíos y entradas validadas. | OE6 | backend/app/repository.py; evidence/11-fastapi/api_v1_contents.json; evidence/14-testing/playwright.json |
| RF11 | Dashboard interactivo | Presentar Resumen, Catálogo, Análisis, Predicción, Modelo y Procesamiento. | Los seis módulos consumen la API y presentan carga, error y ausencia de resultados. | OE6 | frontend/src/main.tsx; evidence/12-dashboard/01-summary.png; evidence/14-testing/playwright.json |
| RF12 | Orquestación Airflow | Ejecutar los DAGs de ETL y entrenamiento y seguir el entrenamiento disparado por ETL. | Se registran tres ejecuciones exitosas por entorno y el enlace real mediante trigger_run_id. | OE6 | evidence/08-airflow/success.json; evidence/13-kubernetes/acceptance.json; airflow/dags/etl_pipeline_dag.py |
| RF13 | Registro y versionado MLflow | Registrar parámetros, métricas, pipeline y versión; recuperar el modelo publicado. | La recuperación reproduce diez predicciones y corresponde a la versión publicada de cada entorno. | OE6 | evidence/10-mlflow/recovery.json; evidence/13-kubernetes/mlflow-recovery.json; evidence/09-machine-learning/metrics.json |

## Requerimientos no funcionales

Los códigos son los mismos del apartado 3.2 del informe. Cada código tiene una única definición; puede citarse en varias evidencias.

| Código | Nombre | Descripción | Criterio de aceptación | Objetivo | Evidencia |
|---|---|---|---|---|---|
| RNF01 | Modularidad | Separar ETL, entrenamiento, almacenamiento, API e interfaz. | Las responsabilidades e interfaces se identifican en módulos y diagramas C4. | OE1 | docs/architecture/components.mmd; backend/app; etl/src; machine-learning/src |
| RNF02 | Portabilidad y versiones | Definir imágenes, dependencias y despliegues locales reproducibles. | Compose y Kubernetes disponen de configuraciones y versiones fijadas. | OE2 | docker-compose.yml; kubernetes/core.yaml; requirements.lock.txt; frontend/package-lock.json |
| RNF03 | Persistencia y recursos | Conservar datos entre reinicios y ejecutar servicios pesados por etapas. | Existen volúmenes/PVC propios; Minikube usa 2 CPU y 4 GiB; no se exige simultaneidad completa. | OE2 | evidence/07-postgresql/persistence.log; evidence/13-kubernetes/acceptance.json; kubernetes/base.yaml |
| RNF04 | Separación de aprendizaje y evaluación | Excluir rating de las entradas, deduplicar y reservar prueba independiente. | Semilla 42, partición 80/20 y CV interna; cero coincidencias verificadas entre particiones. | OE5 | evidence/09-machine-learning/split-verification.json; machine-learning/src/train.py |
| RNF05 | Rendimiento y métricas reales | Informar tiempos ETL, tamaños, consultas y latencias bajo condiciones identificadas. | Las muestras y errores acompañan las medias/P95; no se extrapola una mejora >60 % frente a bases relacionales. | OE7 | data/processed/etl_metrics.json; evidence/15-performance/api.json; evidence/15-performance/storage_queries.json |
| RNF06 | Reproducibilidad | Identificar fuente, semilla, dependencias, particiones y modelo utilizado. | Los hashes y versiones permiten relacionar datos, entrenamiento e inferencia. | OE7 | data/metadata/source.json; requirements.lock.txt; evidence/09-machine-learning/metrics.json |
| RNF07 | Validación de entradas | Aplicar esquemas de entrada, SQL parametrizado y restricciones relacionales. | La API rechaza entradas inválidas y controla ausencia de datos/modelo sin fabricar respuestas. | OE6 | backend/app/schemas.py; backend/app/repository.py; evidence/14-testing/unit.xml; evidence/14-testing/integration.xml |
| RNF08 | Usabilidad | Ofrecer interfaz en español, adaptable y con estados de carga, error y vacío. | Las capturas y dos casos funcionales documentan el recorrido y el error de red inducido. | OE6 | frontend/src/styles.css; frontend/tests/e2e.spec.ts; evidence/14-testing/playwright.json |
| RNF09 | Protección de credenciales | Mantener secretos en el entorno local y excluirlos de la distribución pública. | La plantilla no contiene contraseñas; la revisión guardada no detecta los secretos locales en archivos publicables. | OE6 | .env.example; .gitignore; evidence/16-delivery/github-readiness.json |
| RNF10 | Integridad de datos y artefactos | Validar hashes y reemplazar atómicamente archivos de publicación. | Un artefacto o promoción inválidos no se presentan como modelo disponible ni reemplazan un puntero válido. | OE7 | shared/io.py; backend/app/model_service.py; tests/test_model_integrity.py; evidence/14-testing/unit.xml |
| RNF11 | Trazabilidad de resultados | Relacionar objetivos, ejecuciones, métricas y evidencias por entorno. | Las rutas existen y las versiones Compose/Kubernetes se distinguen en la documentación. | OE7 | evidence/INDICE_EVIDENCIAS.md; evidence/08-airflow/success.json; evidence/13-kubernetes/acceptance.json |

## Correspondencia con RF1–RF6 del ejemplo del ingeniero

El prefijo RF seguido de una cifra sin cero identifica el ejemplo; RF01–RF13 identifica el catálogo interno. No son numeraciones intercambiables.

| Código del ejemplo | Requerimiento de referencia | Códigos internos | Correspondencia y diferencia real |
|---|---|---|---|
| RF1 | Ingesta automatizada de dataset comprimido en HDFS y almacenamiento relacional | RF02, RF06, RF08 | La implementación ingiere el CSV canónico sin compresión y publica PostgreSQL después de transformar. La descompresión automática no forma parte del pipeline. |
| RF2 | Limpieza y normalización de nulos y fechas | RF02, RF03 | PySpark realiza la transformación principal; Pandas se usa en EDA y aprendizaje. Los desconocidos permanecen nulos. |
| RF3 | Consultas Spark SQL y Hive | RF07 | Ambos motores participan; las tablas externas Hive leen Parquet en HDFS. |
| RF4 | Exportación columnar Parquet | RF05 | Hay resultado distribuido y exportación escalar para entrenamiento/entrega. |
| RF5 | Entrenamiento y evaluación de clasificador género/rating | RF09, RF13, RNF04 | Se mantiene exclusivamente rating, conforme al objetivo aprobado; no se implementó predicción de género. |
| RF6 | Dashboard interactivo de indicadores | RF10, RF11 | React consume FastAPI para explorar el catálogo, analítica e inferencia. |

## Diferencias de alcance que no deben ocultarse

- El ejemplo utiliza 8.807 títulos. Amazon Prime Movies and TV Shows tiene 9.668 registros y 12 variables en la fuente conservada.
- HBase aparece como ampliación opcional en el apartado 2.3.4 aprobado. El apartado 2.3.5 describe Kafka como complemento posible para eventos; no se implementó esa prueba. Esto no constituye una exoneración formal adicional del ingeniero.
- AWS/Azure, streaming en vivo y Allure no están implementados. La infraestructura es local con Docker y Minikube; las pruebas guardadas usan Pytest, Vitest y Playwright.
- La reducción de bytes (44,35 %) y la diferencia de medias CSV/Parquet (aprox. 33,8 %) miden fenómenos distintos. No existe una comparación equivalente con PostgreSQL que demuestre el >60 % del ejemplo.
- Si el ingeniero exige literalmente la variante comprimida, Kafka, HBase, nube pública o la comparación relacional del ejemplo, su aceptación queda pendiente de confirmación; la documentación no afirma haberlos implementado.

## Lectura de las evidencias

Las carpetas pueden contener intentos fallidos y éxitos posteriores. El criterio de aceptación se apoya en el run identificado y su estado, no en la mera existencia de un archivo. Compose y Kubernetes tienen versiones locales diferentes del modelo: 20261205T205919Z-754e3687 y 20261205T220626Z-5e841198, respectivamente. No se deben mezclar sus capturas o tiempos.

El analista consulta y solicita estimaciones; el administrador prepara y supervisa las etapas. Kaggle es una fuente estática externa, sin acceso a sistemas privados de Amazon.
