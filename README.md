# Amazon Prime Analytics

**Plataforma de analítica distribuida y predicción de contenidos**

Proyecto académico de la asignatura Tecnologías Emergentes I, Universidad Privada del Valle. Integra Cloud Computing, Big Data y Machine Learning en un prototipo funcional para explorar el catálogo histórico de Amazon Prime Video, transformar sus datos y estimar la clasificación de audiencia (`rating`) de un contenido.

El sistema conecta un pipeline ETL distribuido, consultas analíticas, almacenamiento relacional, entrenamiento y registro de modelos, una API REST y una aplicación web interactiva. Puede desplegarse localmente mediante Docker Compose o Kubernetes con Minikube.

| Catálogo analizado | Películas | Series | Despliegues |
|---:|---:|---:|---:|
| 9.668 contenidos | 7.814 | 1.854 | Docker Compose y Kubernetes |

No es un producto oficial de Amazon. El CSV no contiene demanda, ingresos ni preferencias de usuarios. La categoría estimada no sustituye una clasificación oficial.

## Contenido

- [Funcionalidades y arquitectura](#funcionalidades-y-arquitectura)
- [Interfaz del sistema](#interfaz-del-sistema)
- [Tecnologías](#tecnologías)
- [Estructura](#estructura)
- [Preparación y primera ejecución](#preparación-y-primera-ejecución)
- [Demostración con Compose](#demostración-con-compose)
- [Kubernetes y Minikube](#kubernetes-y-minikube)
- [Pruebas y resultados](#pruebas-y-resultados)
- [Datos y reproducibilidad](#datos-y-reproducibilidad)
- [Documentación técnica](#documentación-técnica)
- [Limitaciones](#limitaciones)
- [Integrantes](#integrantes)

## Funcionalidades y arquitectura

- Validación, limpieza, nulos, fechas, géneros y duraciones diferenciadas entre películas y series.
- Spark Master/Worker, HDFS, Parquet y diez consultas analíticas Hive.
- Publicación transaccional en PostgreSQL; búsqueda, filtros combinados, orden y paginación.
- TF-IDF para la descripción, géneros, tipo y año; comparación entre Dummy y regresión logística con validación cruzada.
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

### Arquitectura y metodologías

| Enfoque | Aplicación en el proyecto |
|---|---|
| Modelo C4 | Representación del contexto, contenedores y componentes del sistema. |
| CRISP-DM | Comprensión del negocio, comprensión de los datos, preparación de los datos, modelado, evaluación y despliegue. |
| MLOps | Orquestación, registro de experimentos, versionado, publicación controlada e integridad del modelo. |

Consultar los [diagramas de arquitectura](docs/architecture) y la [metodología CRISP-DM](docs/methodology/CRISP_DM.md).

## Interfaz del sistema

La aplicación React consume la API mediante Nginx y presenta seis módulos:

| Módulo | Funcionalidad |
|---|---|
| Resumen | Indicadores y distribuciones principales del catálogo. |
| Catálogo | Búsqueda, filtros combinados, orden, paginación y detalle de contenidos. |
| Análisis | Distribuciones y duración de los contenidos según los filtros. |
| Predicción | Estimación de la clasificación de audiencia mediante el modelo publicado. |
| Modelo | Versión, métricas de evaluación y comparación con la línea base. |
| Procesamiento | Estado y última publicación de los datos. |

### Dashboard

![Dashboard de Amazon Prime Analytics](evidence/12-dashboard/01-summary.png)

### Predicción de clasificación de audiencia

![Formulario y resultado de predicción](evidence/12-dashboard/02-prediction.png)

Las imágenes corresponden a evidencias guardadas del despliegue Compose. El resultado de una nueva predicción depende de la versión del modelo publicado.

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
backend/               API REST e inferencia
frontend/              React, estilos y pruebas
shared/                Configuración, contratos y escritura atómica
etl/                   Ingesta, Spark y publicación PostgreSQL
machine-learning/      Código de entrenamiento del modelo
airflow/dags/          DAG ETL y DAG de entrenamiento
infrastructure/        Hadoop, Hive y esquema PostgreSQL
kubernetes/            Manifiestos canónicos
scripts/               Preparación, despliegue, validación y empaquetado
tests/                 Pruebas unitarias y de integración
data/                  raw/, processed/ y metadata/
docs/                  Guía, arquitectura, API y metodología
evidence/              Resultados reales, capturas y evidencias versionadas
deliverables/          Manifiesto de entregables
~~~

## Preparación y primera ejecución

### Requisitos previos

| Requisito | Detalle |
|---|---|
| Sistema operativo | Windows 11, PowerShell y WSL2. |
| Contenedores | Docker Desktop con contenedores Linux. |
| Herramientas locales | Python 3.11, Node.js 24 y Edge para las pruebas del frontend. |
| Recursos | Equipo de referencia con 12 GB de RAM; Minikube utiliza 4 GiB y dos CPU. |
| Conectividad y disco | Conexión para descargar dependencias y espacio suficiente para las imágenes y datos. |

### Instalación y preparación completa

Clonar el repositorio mediante la URL disponible en el botón **Code** de GitHub. Abrir la carpeta `amazon-prime-analytics` en Visual Studio Code y una terminal PowerShell en la raíz, donde se encuentra `docker-compose.yml`.

Iniciar Docker Desktop y comprobar que responde:

~~~powershell
docker info
~~~

Ejecutar las etapas siguientes en orden la primera vez, o cuando sea necesario reconstruir el entorno completo:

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

| Etapa | Función |
|---|---|
| Prepare-Environment / Initialize | Preparar herramientas, entorno local y configuración. |
| Build | Construir las imágenes necesarias. |
| Data | Ingestar, limpiar, transformar y publicar el catálogo mediante HDFS, Spark y PostgreSQL. |
| Hive | Ejecutar las consultas analíticas sobre Parquet en HDFS. |
| Airflow | Verificar los DAGs de ETL y entrenamiento, incluido el entrenamiento encadenado. |
| Web | Preparar y validar la API y la aplicación web. |

La etapa `Web` puede reconstruir imágenes y ejecutar pruebas de navegador. Para abrir el sistema cuando los datos y el modelo ya están preparados no es necesario repetir todas las etapas.

## Demostración con Compose

### Inicio rápido mediante PowerShell

Con datos y modelo preparados, ejecutar desde la raíz del proyecto. Si existe el perfil Minikube, detenerlo antes. Omitir `StopKubernetes` si nunca se creó. Detener servicios pesados de etapas anteriores, cuando estén activos:

~~~powershell
./scripts/deployment/Run-Stage.ps1 StopKubernetes
docker compose --profile '*' stop namenode datanode spark-master spark-worker metastore hiveserver2 airflow-scheduler airflow-webserver
docker compose --profile ml up -d postgres mlflow backend frontend
Invoke-RestMethod http://127.0.0.1:8000/ready
docker compose ps
docker compose images
docker compose logs --tail 30 backend
~~~

### Inicio desde Docker Desktop

Cuando las imágenes, contenedores, volúmenes, datos y modelo ya existen, también se puede utilizar la interfaz gráfica de Docker Desktop:

1. Abrir **Containers** y expandir el grupo `amazon-prime-analytics`.
2. Iniciar `amazon-prime-analytics-postgres-1` y esperar a que PostgreSQL esté disponible.
3. Iniciar `amazon-prime-analytics-mlflow-1` y `amazon-prime-analytics-backend-1`.
4. Verificar que la API responde en `http://127.0.0.1:8000/ready`.
5. Iniciar `amazon-prime-analytics-frontend-1` y abrir la aplicación web.

MLflow es útil para consultar experimentos y modelos; no es imprescindible para la inferencia ordinaria si el artefacto local ya está publicado. El botón Play del grupo completo puede iniciar servicios pesados que no hacen falta para consultar la aplicación.

`amazon-prime-analytics` es el grupo Compose. `prime-analytics` es el contenedor/nodo Minikube, no un segundo grupo Compose. No es necesario ejecutar ambos despliegues a la vez.

### Servicios y URLs

| Servicio | Compose | Función |
|---|---|---|
| Frontend | http://127.0.0.1:3000 | Dashboard y predicción |
| Estado de la API | http://127.0.0.1:8000/ready | Disponibilidad de datos y modelo |
| API / Swagger | http://127.0.0.1:8000/docs | Consultas e inferencia |
| MLflow | http://127.0.0.1:5000 | Experimentos y modelos |
| Airflow | http://127.0.0.1:8080 | Disponible durante su etapa |
| Spark Master | http://127.0.0.1:8081 | Worker y aplicaciones durante etapa Spark |
| NameNode | http://127.0.0.1:9870 | HDFS durante etapas de datos |
| HiveServer2 | http://127.0.0.1:10002 | Estado durante etapa Hive |
| PostgreSQL | 127.0.0.1:5432 | Catálogo relacional |

Las interfaces de Airflow, Spark, HDFS y Hive requieren sus servicios correspondientes; no están todas disponibles durante el arranque ligero. Para revisar ejecuciones anteriores de Airflow, con sus metadatos preparados, se puede iniciar únicamente su webserver:

~~~powershell
docker compose --profile airflow up -d --no-deps airflow-webserver
~~~

Este modo permite inspeccionar el historial, no ejecutar un DAG completo. Consultar la [guía de operación](docs/GUIA_PRESENTACION.md) para la ejecución por etapas.

### Ejemplo de predicción mediante la API

Con la API disponible, ejecutar en PowerShell:

~~~powershell
$entrada = @{
    type = 'Movie'
    release_year = 2020
    listed_in = 'Drama, Comedy'
    description = 'A family reunites after a long journey across the country.'
}
$respuesta = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/predict -ContentType 'application/json' -Body ($entrada | ConvertTo-Json)
$respuesta | ConvertTo-Json -Depth 6
~~~

La respuesta incluye `rating`, `model_version`, `notice` y `probabilities`. La clasificación es una estimación del modelo, no una clasificación oficial. Para más endpoints, consultar el [contrato de la API](docs/api/CONTRATO.md).

### Detener el entorno

~~~powershell
./scripts/deployment/Run-Stage.ps1 Stop
~~~

Este procedimiento conserva los volúmenes. No utilizar limpieza global ni borrado de volúmenes como parte del cierre normal.

## Kubernetes y Minikube

Cada despliegue tiene base, HDFS, MLflow, datos procesados y modelos propios. Comparten código/configuración de solo lectura y el CSV fuente, copiado al PVC. Los resultados versionados de Kubernetes se encuentran en `evidence/13-kubernetes/`; los registros temporales de `runtime/` se generan localmente. No necesita servicios Compose activos ni modifica el modelo publicado de Compose.

Preparar y validar el entorno completo cuando todavía no disponga de datos y modelo propios:

~~~powershell
./scripts/deployment/Run-Stage.ps1 KubernetesValidate
~~~

Para abrir la aplicación con el clúster previamente preparado, sin repetir el entrenamiento:

~~~powershell
./scripts/deployment/Run-Stage.ps1 KubernetesWeb
~~~

El controlador detiene Compose. Pulsar Play únicamente sobre el contenedor `prime-analytics` no garantiza la disponibilidad de los pods ni crea los reenvíos de puertos necesarios.

Dejar esa terminal abierta para reenvíos 3000, 8000 y 5000. En otra:

~~~powershell
.tools/kubectl.exe --context=prime-analytics -n prime-analytics get pods,deployments,statefulsets,services,pvc
~~~

Con los reenvíos activos, las URLs del frontend, Swagger y MLflow son las mismas que en Compose. Ctrl+C cierra los reenvíos. Para detener el perfil y regresar al arranque ligero de Compose:

~~~powershell
./scripts/deployment/Run-Stage.ps1 StopKubernetes
docker compose --profile ml up -d postgres mlflow backend frontend
Invoke-RestMethod http://127.0.0.1:8000/ready
~~~

No ejecutar ambos entornos completos simultáneamente. [Guía con comandos y recuperación](docs/GUIA_PRESENTACION.md). `kubernetes/workloads/` contiene Jobs derivados durante ejecución y se excluye de Git; se conservan sus templates canónicos.

## Pruebas y resultados

### Ejecución de las pruebas

Con las herramientas y servicios requeridos ya preparados, ejecutar desde la raíz del proyecto:

~~~powershell
.venv/Scripts/python.exe -m pytest tests --ignore=tests/integration -q --junitxml=evidence/14-testing/unit.xml
docker compose run --rm --no-deps etl python -m pytest etl/tests -q --junitxml=evidence/14-testing/spark-unit.xml
npm --prefix frontend test
npm exec --prefix frontend -- playwright test --config frontend/playwright.config.ts
~~~

Integración y recuperación: `.venv/Scripts/python.exe -m scripts.validation.post_web` con web, PostgreSQL y MLflow preparados. El script utiliza las credenciales locales sin imprimirlas.

### Resultados registrados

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

### Evaluación visual del modelo

![Comparación entre el modelo y la línea base](evidence/09-machine-learning/baseline_comparison.png)

[Consultar la matriz de confusión](evidence/09-machine-learning/confusion_matrix.png) y las [métricas de evaluación](evidence/09-machine-learning/metrics.json).

## Datos y reproducibilidad

Fuente: [Amazon Prime Movies and TV Shows, shivamb/Kaggle](https://www.kaggle.com/datasets/shivamb/amazon-prime-movies-and-tv-shows). Licencia declarada por su API: CC0: Public Domain; respuesta conservada en `data/metadata/kaggle_license.json`.

El CSV canónico `data/raw/amazon_prime_titles.csv` y Parquet son pequeños y pueden versionarse. Si falta el CSV, obtenerlo de Kaggle y colocarlo en esa ruta sin cambiar sus columnas. `Data` genera las exportaciones; `Train` o `Airflow` generan modelos.

### Contenido del repositorio

Se versionan el código fuente, Dockerfiles, manifiestos canónicos, DAGs, archivos de dependencias y bloqueo de versiones, documentación técnica, datos canónicos, figuras y métricas útiles.

El archivo `.gitignore` excluye credenciales locales, herramientas descargadas, entornos virtuales, dependencias instaladas, archivos temporales, Jobs derivados, el CSV exportado, el historial de modelos entrenados y la documentación académica privada. Los modelos y los reportes de ejecución excluidos se generan localmente mediante los procedimientos documentados; no se requiere un paquete ZIP para ejecutar el proyecto.

No se ignoran globalmente las extensiones de datos: el CSV original y el Parquet canónico se conservan en el repositorio.

## Documentación técnica

| Documento | Contenido |
|---|---|
| [Guía de presentación y operación](docs/GUIA_PRESENTACION.md) | Preparación, arranque gráfico y por comandos, demostración y solución de problemas. |
| [Decisiones técnicas](docs/DECISIONES_TECNICAS.md) | Justificación de tecnologías, arquitectura y decisiones de implementación. |
| [Matriz de trazabilidad](docs/MATRIZ_TRAZABILIDAD.md) | Relación entre objetivos, requerimientos y evidencias. |
| [Contrato de la API](docs/api/CONTRATO.md) | Endpoints, parámetros y respuestas. |
| [Diagramas de arquitectura](docs/architecture) | Modelo C4, integración, base de datos y despliegue. |
| [Metodología CRISP-DM](docs/methodology/CRISP_DM.md) | Aplicación de las fases metodológicas al proyecto. |
| [Índice de evidencias](evidence/INDICE_EVIDENCIAS.md) | Ubicación de resultados y evidencias; algunos registros se generan localmente. |
| [Referencias](docs/REFERENCIAS.md) | Fuentes técnicas del proyecto. |

## Limitaciones

- El dataset es histórico y no contiene datos de demanda, ingresos ni preferencias de usuarios.
- La predicción estima una clasificación de audiencia; no reemplaza una clasificación oficial. El rendimiento del modelo es moderado y existe desbalance de clases.
- Un DataNode con replicación 1 y un nodo Minikube no ofrecen alta disponibilidad.
- Las mediciones de la API son secuenciales y no representan pruebas de carga concurrente.
- HBase, Kafka, nube pública y Allure no forman parte de la implementación actual del prototipo.

## Integrantes

- Bustamente Gonzales Jhair Lizandro
- Gomez Velasco Hernan
- Machaca Cruz Sebastian Oscar
- Mamani Huaycho Miguel Sebastián
- Mena Colque Rudy Leonel
