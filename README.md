# Amazon Prime Analytics

Prototipo académico de Tecnologías Emergentes I, Universidad Privada del Valle. Conecta procesamiento distribuido, almacenamiento, análisis y predicción de la clasificación de audiencia (`rating`) del catálogo histórico de Amazon Prime Video.

No es un producto oficial de Amazon. El CSV no contiene demanda, ingresos ni preferencias de usuarios. La categoría estimada no sustituye una clasificación oficial.

## Funcionalidades y arquitectura

- Validación, limpieza, nulos, fechas, géneros y duraciones diferenciadas entre películas y series.
- Spark Master/Worker, HDFS, Parquet y diez consultas analíticas Hive.
- Publicación transaccional en PostgreSQL; búsqueda, filtros combinados, orden y paginación.
- TF-IDF, tipo y año; comparación entre Dummy y regresión logística con validación cruzada.
- Registro MLflow, modelos versionados, comprobación de hash y recuperación.
- Dos DAGs Airflow: ETL y entrenamiento, enlazados mediante una tarea real.
- React con Resumen, Catálogo, Análisis, Predicción, Modelo y Procesamiento.
- Alternativas Compose y Minikube, ejecutadas por etapas.

~~~mermaid
flowchart LR
    CSV[CSV original] --> HDFS --> Spark[Spark Master y Worker]
    Spark --> Parquet --> Hive
    Spark --> PostgreSQL --> API[FastAPI]
    Parquet --> ML[Entrenamiento sklearn]
    ML --> MLflow
    ML --> Modelo[Artefacto versionado] --> API --> React
    Airflow --> Spark
    Airflow --> Hive
    Airflow --> ML
~~~

C4 describe la arquitectura; CRISP-DM relaciona comprensión, preparación, modelado, evaluación y despliegue. MLOps aporta orquestación, trazabilidad y publicación controlada. [Diagramas](docs/architecture) y [CRISP-DM](docs/methodology/CRISP_DM.md).

## Tecnologías

| Área | Herramientas y versiones |
|---|---|
| Frontend | React 19, TypeScript 5.8.3, Vite 6.3.5, Recharts 2.15.3, Nginx 1.27.5 |
| Backend | Python 3.11.9, FastAPI 0.115.12, Uvicorn 0.34.2, psycopg 3.2.9 |
| Big Data | Spark 3.5.3, Hadoop/HDFS 3.3.6, Hive 4.0.1, Parquet/PyArrow 19.0.1 |
| Machine Learning | scikit-learn 1.6.1, pandas 2.2.3, joblib 1.4.2 |
| MLOps/orquestación | MLflow 2.22.0, Airflow 2.10.5, LocalExecutor y una tarea simultánea |
| Infraestructura | Docker Desktop/WSL2, Compose, Minikube 1.35.0, Kubernetes/kubectl 1.32.0 |
| Pruebas | Pytest 8.3.5, Vitest 3.1.1, Playwright 1.51.1 y Edge |

Requisitos y locks Linux por servicio junto a sus Dockerfiles. `requirements.lock.txt` corresponde a Windows. Java 17 se instala en las imágenes; no se necesita Java en Windows.

## Estructura

~~~text
backend/               API e inferencia
frontend/              React, estilos y pruebas
shared/                Configuración, contratos y escritura atómica
etl/                   Ingesta, Spark y publicación PostgreSQL
machine-learning/      Entrenamiento e historial local de modelos
airflow/dags/          DAG ETL y DAG de entrenamiento
infrastructure/        Hadoop, Hive y esquema PostgreSQL
kubernetes/            Manifiestos canónicos
scripts/               Preparación, despliegue, validación y empaquetado
tests/                 Pruebas unitarias y de integración
data/                  raw/, processed/ y metadata/
docs/                  Guías, arquitectura, API y metodología
  informe/             Único informe definitivo Word/PDF
    base/              Capítulos 1 y 2 aprobados, conservados intactos
evidence/              Resultados reales, capturas y registros
deliverables/          Presentación, ZIP y manifiesto
~~~

## Preparación y primera ejecución

Windows 11, PowerShell y Docker Desktop con WSL2/contenedores Linux. Equipo de referencia: 12 GB RAM; Minikube usa 4 GiB y dos CPU. Se necesita conexión para descargar dependencias y espacio para las imágenes. Node.js 24 y Edge se requieren para las pruebas de frontend; Word únicamente para regenerar el PDF.

Abrir `amazon-prime-analytics` en VS Code y una terminal PowerShell en esa raíz. Después de extraer el ZIP o clonar la URL real que publique su propietario:

~~~powershell
./scripts/setup/Prepare-Environment.ps1
./scripts/setup/Initialize.ps1
./scripts/deployment/Run-Stage.ps1 Build
./scripts/deployment/Run-Stage.ps1 Data
./scripts/deployment/Run-Stage.ps1 Hive
./scripts/deployment/Run-Stage.ps1 Airflow
./scripts/deployment/Run-Stage.ps1 Web
~~~

`Initialize` genera contraseñas locales independientes en `.env`. Conservarlas mientras existan los volúmenes. `.env.example` enumera las variables sin secretos. `Data` verifica dos ejecuciones sin duplicar el catálogo. `Airflow` comprueba ambos DAGs y su enlace real. Para reentrenar sin repetir el ETL: `./scripts/deployment/Run-Stage.ps1 Train`.

## Demostración con Compose

Con datos y modelo preparados:

~~~powershell
docker compose --profile ml up -d postgres mlflow backend frontend
Invoke-RestMethod http://127.0.0.1:8000/ready
docker compose ps
docker compose images
docker compose logs --tail 30 backend
~~~

`amazon-prime-analytics` es el grupo Compose. `prime-analytics` es el contenedor/nodo Minikube, no un segundo grupo Compose.

| Servicio | Compose | Función |
|---|---|---|
| Frontend | http://127.0.0.1:3000 | Dashboard y predicción |
| API / Swagger | http://127.0.0.1:8000/docs | Consultas e inferencia |
| MLflow | http://127.0.0.1:5000 | Experimentos y modelos |
| Airflow | http://127.0.0.1:8080 | Disponible durante su etapa |
| Spark Master | http://127.0.0.1:8081 | Worker y aplicaciones durante etapa Spark |
| NameNode | http://127.0.0.1:9870 | HDFS durante etapas de datos |
| HiveServer2 | http://127.0.0.1:10002 | Estado durante etapa Hive |
| PostgreSQL | 127.0.0.1:5432 | Catálogo relacional |

Detener conservando los volúmenes: `./scripts/deployment/Run-Stage.ps1 Stop`. No usar limpieza global ni borrado de volúmenes como procedimiento normal.

## Kubernetes y Minikube

Cada despliegue tiene base, HDFS, MLflow, datos procesados y modelos propios. Comparten código/configuración de solo lectura y el CSV fuente, copiado al PVC. La evidencia Kubernetes queda en `evidence/13-kubernetes/runtime`. No necesita servicios Compose activos ni modifica el modelo publicado de Compose.

Validar por completo antes de exponer; después iniciar la demostración sin reconstruir ni entrenar:

~~~powershell
./scripts/deployment/Run-Stage.ps1 KubernetesValidate
./scripts/deployment/Run-Stage.ps1 KubernetesWeb
~~~

Dejar esa terminal abierta para reenvíos 3000, 8000 y 5000. En otra:

~~~powershell
.tools/kubectl.exe --context=prime-analytics -n prime-analytics get pods,deployments,statefulsets,services,pvc
~~~

Ctrl+C cierra los reenvíos. Para detener el perfil y regresar a Compose:

~~~powershell
./scripts/deployment/Run-Stage.ps1 StopKubernetes
./scripts/deployment/Run-Stage.ps1 Web
~~~

No ejecutar ambos entornos completos simultáneamente. [Guía con comandos y recuperación](docs/GUIA_PRESENTACION.md). `kubernetes/workloads/` contiene Jobs derivados durante ejecución y se excluye de Git; se conservan sus templates canónicos.

## Pruebas y resultados

~~~powershell
.venv/Scripts/python.exe -m pytest tests --ignore=tests/integration -q --junitxml=evidence/14-testing/unit.xml
docker compose run --rm --no-deps etl python -m pytest etl/tests -q --junitxml=evidence/14-testing/spark-unit.xml
npm --prefix frontend test
npm exec --prefix frontend -- playwright test --config frontend/playwright.config.ts
~~~

Integración y recuperación: `.venv/Scripts/python.exe -m scripts.validation.post_web` con web, PostgreSQL y MLflow preparados. El script utiliza las credenciales locales sin imprimirlas.

<!-- RESULTADOS:INICIO -->
El CSV contiene 9.668 títulos: 7.814 películas y 1.854 series. El ETL distribuido conservó 9.668 filas, con cero rechazados y cero identificadores duplicados. La ejecución publicada tardó 26,809 s (360,63 filas/s). Parquet ocupa 2.592.252 bytes frente a 4.658.324 del CSV equivalente: reducción del 44,35 %.

El modelo `logistic_c3` utilizó 9.068 ejemplos elegibles: 7.254 de entrenamiento/validación y 1.814 de prueba. En prueba: accuracy 35,34 %, precision macro 27,85 %, recall macro 36,06 % y F1 macro 29,80 %; Dummy obtuvo F1 macro 2,06 %. Se verificó cero solapamiento de identificadores, títulos normalizados y descripciones largas entre particiones.

| Verificación | Resultado |
|---|---|
| Pytest unitarias / Spark / integración | 20 / 3 / 4 correctas |
| Vitest | 1 correcta |
| Playwright | 2 correctas en Compose y 2 en Kubernetes |
| Airflow | Entrenamiento, ETL y entrenamiento encadenado exitosos en ambos despliegues |
| Aislamiento Kubernetes | PVC propios; hashes de datos/modelo de Compose conservados |

La API respondió sin errores en 90 peticiones secuenciales IPv4. Media / P95: resumen 41,03 / 55,34 ms; catálogo 32,13 / 50,76 ms; predicción 23,82 / 41,49 ms. Los JSON conservan las muestras y condiciones: `data/processed/etl_metrics.json`, `evidence/09-machine-learning/metrics.json` y `evidence/15-performance/`.
<!-- RESULTADOS:FIN -->

Las métricas proceden de ejecuciones reales. Las latencias no representan una prueba de carga concurrente y el modelo tiene rendimiento moderado y clases desbalanceadas.

## Datos, GitHub y entrega

Fuente: [Amazon Prime Movies and TV Shows, shivamb/Kaggle](https://www.kaggle.com/datasets/shivamb/amazon-prime-movies-and-tv-shows). Licencia declarada por su API: CC0: Public Domain; respuesta conservada en `data/metadata/kaggle_license.json`.

El CSV canónico `data/raw/amazon_prime_titles.csv` y Parquet son pequeños y pueden versionarse. Si falta el CSV, obtenerlo de Kaggle y colocarlo en esa ruta sin cambiar sus columnas. `Data` genera las exportaciones; `Train` o `Airflow` generan modelos.

Git conserva código, Dockerfiles, manifiestos, DAGs, locks, documentación, datos canónicos, figuras y métricas útiles. Excluye credenciales, herramientas, entornos, dependencias instaladas, logs/reportes temporales, Jobs derivados, CSV exportado e historial de modelos. Modelos y logs académicos se distribuyen en el ZIP y se conservan localmente. No se ignoran globalmente las extensiones de datos.

- [Informe definitivo](docs/informe/Informe_Amazon_Prime.docx) y [PDF](docs/informe/Informe_Amazon_Prime.pdf).
- Presentación y ZIP: `deliverables/`; `MANIFIESTO.json` identifica el ZIP por SHA-256.
- [Guía de presentación y operación](docs/GUIA_PRESENTACION.md).
- [Guion de defensa para cinco integrantes, máximo 15 minutos](docs/GUION_DEFENSA.md).
- [Índice de evidencias](evidence/INDICE_EVIDENCIAS.md) y [decisiones técnicas](docs/DECISIONES_TECNICAS.md).

Un DataNode con replicación 1 y un nodo Minikube no ofrecen alta disponibilidad. HBase, Kafka, nube pública y Allure no forman parte del alcance aprobado que se entrega. Este proyecto no configura un remoto ni publica en GitHub.

## Integrantes

- Bustamente Gonzales Jhair Lizandro
- Gomez Velasco Hernan
- Machaca Cruz Sebastian Oscar
- Mamani Huaycho Miguel Sebastián
- Mena Colque Rudy Leonel

