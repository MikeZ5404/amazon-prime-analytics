# Decisiones técnicas de Amazon Prime Analytics

Describe decisiones ya implementadas, sus razones y límites. No introduce cambios al sistema. El alcance proviene de los capítulos aprobados; la comparación con el ejemplo del ingeniero se explicita en [MATRIZ_TRAZABILIDAD.md](MATRIZ_TRAZABILIDAD.md).

## Datos y alcance

| Decisión | Qué se decidió | Motivo y beneficio | Limitación |
|---|---|---|---|
| Catálogo histórico | Se conserva Amazon Prime Movies and TV Shows, publicado por shivamb (Shivam Bansal) en Kaggle: 9.668 filas, 12 variables; 7.814 películas y 1.854 series. | Mantiene el caso de estudio y permite relacionar fuente, EDA y resultados. | No describe el catálogo actual ni demanda, usuarios, ingresos o preferencias. |
| Procedencia y licencia | La fuente se identifica por SHA-256; la respuesta guardada de la API Kaggle declara CC0: Public Domain. | Facilita trazabilidad y redistribución del conjunto con atribución de procedencia. | La licencia registrada no convierte las descripciones en datos actuales ni permite inferir variables ausentes. |
| Información desconocida | Los nulos se conservan; rating ausente o inválido se vuelve desconocido. TV-NR se conserva y el token 16 no se transforma arbitrariamente en 16+. | Evita fabricar países, fechas y etiquetas. | Se reduce la información disponible para analítica y supervisión; country y date_added presentan 8.996 y 9.513 nulos en la fuente. |
| Alcance por lotes | HBase se contempla como ampliación opcional y Kafka como posible prueba complementaria en los capítulos aprobados; no se incorporaron al flujo final. | El CSV estático se procesa con servicios que participan realmente. | No se demuestra acceso HBase ni transmisión de eventos. No consta una exoneración formal adicional del ingeniero; las diferencias con su ejemplo se declaran. |

## Big Data y almacenamiento

| Decisión | Qué se decidió | Motivo y beneficio | Limitación |
|---|---|---|---|
| PySpark como motor principal | Spark 3.5.3 ejecuta limpieza y Spark SQL con Master/Worker; Pandas apoya EDA y aprendizaje. Python 3.11 es común al driver, workers y Airflow. | Demuestra procesamiento distribuido y evita incompatibilidades de serialización. | El tamaño del catálogo no exige Big Data; el objetivo es la integración académica. |
| HDFS con replicación 1 | Hadoop 3.3.6 usa NameNode y un DataNode y conserva CSV, Parquet y rechazados. | Separa archivo fuente y productos distribuidos. | Un DataNode no ofrece tolerancia a su pérdida ni alta disponibilidad. |
| Parquet y exportación escalar | Se conserva Parquet en HDFS y una exportación local equivalente CSV/Parquet; las escrituras exportables usan reemplazo atómico. | Permite consultas columnares y un artefacto pequeño para entrenamiento y entrega. | La reducción de almacenamiento del 44,35 % no equivale a la mejora de tiempos. La comparación guardada tiene caché del sistema operativo sin controlar. |
| Hive y PostgreSQL con responsabilidades distintas | Hive 4.0.1 consulta tablas externas sobre Parquet; PostgreSQL 16.8 sirve a la API y normaliza contenidos, géneros, países y relaciones. | Evita que las consultas web dependan de iniciar Spark/Hive. | Hay dos representaciones del catálogo que deben publicarse de forma coherente; PostgreSQL no sustituye a HDFS. |
| Publicación transaccional e idempotencia | La carga por lotes reemplaza el catálogo dentro de una transacción y elimina dimensiones huérfanas. Claves y relaciones impiden duplicación. | Reduce viajes individuales a la base y evita instantáneas parcialmente publicadas. | El historial etl_runs crece por ejecución; idempotencia del catálogo no significa borrar el historial. |
| Reinicio Hive | Su entrada elimina solamente el PID temporal propio antes de iniciar. | Permite reinicios sin falso proceso activo y preserva metastore/HDFS. | El estado del proceso no prueba por sí solo que una consulta finalizó; se revisan resultados y logs. |

## Machine Learning

| Decisión | Qué se decidió | Motivo y beneficio | Limitación |
|---|---|---|---|
| Objetivo y características | Se predice rating con description, listed_in, type y release_year. Descripción/géneros se vectorizan con TF-IDF; tipo se codifica y año se escala. | Se aprende a partir de metadatos disponibles para inferencia sin introducir la etiqueta. | Rating es una categoría de audiencia, no popularidad ni una puntuación numérica de usuarios. |
| Deduplicación y clases escasas | Se retiene un representante por título/año normalizados y por descripción normalizada idéntica de al menos 40 caracteres. Se excluyen clases con menos de 15 casos tras deduplicar. | Evita coincidencias evidentes entre particiones y permite estratificación/CV. | No detecta toda semejanza semántica y el modelo no aprende las etiquetas excluidas; 9.068 casos resultaron elegibles. |
| Partición y validación | Semilla 42, división estratificada 80/20: 7.254 entrenamiento/validación y 1.814 prueba. CV de tres pliegues solo dentro del entrenamiento, con preprocesamiento en cada pipeline. | La prueba no interviene en elegir C y se conserva una evaluación reservada. | La deduplicación verificada no prueba ausencia de toda dependencia semántica. Reutilizar la prueba para ajustar futuras versiones rompería su función. |
| Selección y publicación | Se comparan Dummy mayoritario y regresión logística balanceada con C=1 y C=3; se elige mayor F1 macro de CV. La puerta exige superar Dummy por más de 0,02 en validación. | El criterio considera clases desbalanceadas y evita elegir por el resultado de prueba. | Logistic_c3 obtuvo F1 macro de prueba 29,80 % y accuracy 35,34 %: hay errores importantes y probabilidades no garantizadas ni calibradas para decisiones oficiales. |

## MLOps y orquestación

| Decisión | Qué se decidió | Motivo y beneficio | Limitación |
|---|---|---|---|
| Airflow LocalExecutor | Airflow 2.10.5 ejecuta una tarea a la vez y separa los DAGs amazon_prime_etl_pipeline y amazon_prime_ml_training. El primero dispara el segundo tras validar la publicación. | Coordina dependencias, reintentos y logs con consumo acotado, sin Redis/Celery. | Ver el webserver solo permite inspeccionar metadatos persistidos; ejecutar tareas requiere scheduler y dependencias de la etapa. |
| Escalado secuencial | Los controladores detienen Spark después de su trabajo, pasan a Hive y luego a MLflow/entrenamiento. El entrenamiento encadenado se identifica por trigger_run_id. | Se ajusta al equipo de 12 GB y sigue la ejecución disparada realmente. | No demuestra que toda la plataforma pueda operar simultáneamente ni capacidad productiva. |
| Registro y recuperación | MLflow 2.22.0 registra parámetros, semilla, hashes, métricas, pipeline y versión de registro. La recuperación guardada reproduce diez predicciones. | Permite identificar y recuperar el modelo que utiliza la API. | La versión de registro MLflow, el run_id y el identificador local del artefacto son identificadores distintos; no se deben equiparar. |
| Integridad y publicación atómica | El puntero publicado contiene versión y SHA-256. La API valida artefacto y metadatos; la promoción comprueba el candidato antes de reemplazar el puntero. | Un modelo corrupto genera indisponibilidad controlada; una promoción inválida conserva el modelo previo. | La integridad no mejora la calidad predictiva ni habilita modelos de origen desconocido. |

## Infraestructura

| Decisión | Qué se decidió | Motivo y beneficio | Limitación |
|---|---|---|---|
| Compose por perfiles | amazon-prime-analytics agrupa servicios por etapas data, hive, ml, airflow y tasks. La demostración normal usa PostgreSQL, API, frontend y MLflow ya preparados. | Simplifica el uso y mantiene memoria disponible. | No es necesario reconstruir, procesar o entrenar cada vez; Web sí puede reconstruir y ejecutar pruebas, por lo que el arranque ligero usa compose up sin --build. |
| Kubernetes independiente | prime-analytics es perfil y namespace de Minikube 1.35.0 con Kubernetes/kubectl 1.32.0, dos CPU y 4 GiB. Base, HDFS, MLflow, logs, datos y modelos tienen PVC propios. | Permite mostrar otra alternativa sin depender de servicios Compose activos; se verificaron hashes de archivos Compose conservados. | El código/configuración y CSV de partida se comparten en lectura; no es independencia física de la computadora ni alta disponibilidad. |
| Montajes y permisos | El CSV y licencia se copian al PVC; datos/modelos permanecen propios y la evidencia se escribe en evidence/13-kubernetes/runtime. El código se monta en solo lectura. | Evita reemplazar el modelo de Compose con un entrenamiento Kubernetes y permite escritura por Airflow. | La evidencia host sigue requiriendo el equipo y los permisos preparados; no se afirma un servicio multiusuario endurecido. |
| Acceso local | Los puertos Compose se publican en 127.0.0.1 y Kubernetes usa port-forward. Se detiene una alternativa antes de iniciar la otra. | Reduce conflictos de puertos y permite reutilizar URLs de demostración. | Las interfaces Spark/HDFS/Hive/Airflow dependen de su etapa; no están todas disponibles al mismo tiempo. El inicio Kubernetes preparado observado fue de 3 min 42 s. |

## Seguridad y reproducibilidad

| Decisión | Qué se decidió | Motivo y beneficio | Limitación |
|---|---|---|---|
| Credenciales locales | Las contraseñas y claves permanecen en .env; .env.example es una plantilla sin valores y .gitignore excluye secretos. | Separa configuración privada y archivos publicables. | Cambiar contraseñas sin actualizar roles puede dejar inaccesibles volúmenes ya inicializados; deben conservarse las credenciales correctas. |
| Dependencias e identificación | Se fijan versiones en requirements/locks, package-lock e imágenes. El CSV conserva SHA-256 ba54b448affd40f0813e470365b6860e647aead3a51e9196b93205eb0f031e8f. | Permite reconstruir el entorno y relacionar artefactos con la fuente. | Los locks no eliminan variaciones de hardware, caché o tiempo de ejecución. Las referencias web pueden corresponder a documentación más reciente. |
| Preservación y evidencia | Stop conserva volúmenes/PVC. Los reportes distinguen intentos fallidos y ejecuciones finales; las métricas se leen del entorno correspondiente. | Protege datos/modelos y evita presentar una carpeta existente como prueba de ejecución. | La revisión documental actual no reejecuta ni actualiza las evidencias. El PDF y ZIP previos pueden quedar desactualizados respecto a la edición manual de los siete documentos. |

