# Guía de presentación — Amazon Prime Analytics

Esta guía describe los procedimientos existentes, revisados en configuración y evidencias. **No se iniciaron servicios ni se repitieron ETL, entrenamientos o pruebas durante esta corrección documental.** Un resultado guardado corresponde a una ejecución anterior; una interfaz abierta muestra el estado actual.

**Carpeta raíz del proyecto:** `C:\Users\MIGUEL\Desktop\Universidad\6to Semestre\Tecnologias Emergentes I\Unidad 4\amazon-prime-analytics`. En VS Code: Archivo → Abrir carpeta → seleccionar esa carpeta. Las terminales indicadas a continuación son **Terminal → Nueva terminal → PowerShell**, situadas en esa raíz, donde está `docker-compose.yml`. Si otra terminal abre fuera de ella, cambiar primero de ubicación.

Terminal: PowerShell de VS Code. Ubicación inicial: cualquier carpeta; este comando entra en la raíz indicada.

~~~powershell
Set-Location -LiteralPath 'C:\Users\MIGUEL\Desktop\Universidad\6to Semestre\Tecnologias Emergentes I\Unidad 4\amazon-prime-analytics'
~~~

## Parte A. Preparación previa, fuera de los 15 minutos

### A1. Qué representa cada elemento de Docker Desktop

| Elemento en Docker Desktop | Tipo | Función | Cuándo encenderlo | Cuándo mantenerlo apagado |
|---|---|---|---|---|
| `amazon-prime-analytics` | Grupo/proyecto Docker Compose | Agrupa contenedores declarados en `docker-compose.yml`. Cada servicio tiene su propio contenedor, red, puertos y persistencia | Uso normal y defensa principal: iniciar individualmente los servicios ligeros de A2 | Al usar Kubernetes; también mantener detenidos los servicios pesados que no correspondan a la etapa |
| `prime-analytics` | Contenedor del nodo Minikube con driver Docker; también nombre del perfil, contexto y namespace propios | Aloja el plano de control Kubernetes, kubelet y los pods del proyecto dentro del nodo | Demostración Kubernetes preparada, mediante `KubernetesWeb` | Durante Compose, salvo inspección sin arranque |
| `netflix-bigdata` | Otro proyecto | Fuera del alcance de esta defensa | Ninguna operación de esta guía lo utiliza | No seleccionarlo ni cambiar su estado |

Compose y Minikube son **alternativas locales independientes**, no dos mitades necesarias de la aplicación. Comparten código y CSV de origen, pero tienen bases, publicación de modelos y almacenamiento operativo separados. Compose utiliza volúmenes PostgreSQL, HDFS, MLflow y logs, además de las carpetas locales `data` y `machine-learning/artifacts`. Kubernetes usa PVC propios: `postgres-data`, `namenode-data`, `datanode-data`, `processed-data`, `model-data`, `mlartifacts` y `airflow-logs`. El controlador monta el proyecto en `/project` para código/configuración; eso no convierte los PVC en los datos operativos de Compose.

En las evidencias, Compose publicó el modelo local `20261205T205919Z-754e3687` y el registro MLflow **7**. Kubernetes publicó `20261205T220626Z-5e841198` en su propio entorno. No comparar números de registros de bases distintas como si fueran una sola.

**Respuesta práctica:** para uso normal encender los servicios ligeros del grupo `amazon-prime-analytics`. Para demostrar Kubernetes, apagar Compose y utilizar `prime-analytics` mediante el controlador. **No mantener ambos despliegues completos activos** en Windows 11 con 12 GB de RAM. Duplica consumo; los reenvíos de Kubernetes no podrán ocupar 3000, 8000 o 5000 si Compose los tiene. Encender solo el contenedor del nodo no siempre produce inmediatamente un conflicto de puertos de Windows: el conflicto aparece cuando los reenvíos intentan usarlos. Aun así, desperdicia memoria.

### A2. Inicio gráfico de Compose, con el proyecto ya preparado

Este método necesita que ya existan imágenes, contenedores, redes, volúmenes, datos procesados y modelo publicado. **Play inicia contenedores existentes**: no crea el proyecto faltante, no construye imágenes ni prepara datos/modelos. Si falta algo, ir a C1 fuera de la exposición.

1. Abrir Docker Desktop desde Inicio y esperar que el motor indique que está disponible.
2. Entrar en **Containers**. Localizar `amazon-prime-analytics` y expandir la flecha de su fila.
3. Si `prime-analytics` está encendido, detener primero su perfil con el procedimiento A5. No tocar `netflix-bigdata`.
4. Localizar `amazon-prime-analytics-postgres-1` y pulsar **Play en esa fila**. Esperar estado Running y, donde se muestre, **healthy**. Si falla, clic en su nombre → **Logs**; buscar que PostgreSQL está listo para conexiones.
5. Iniciar `amazon-prime-analytics-mlflow-1` y `amazon-prime-analytics-backend-1` después de PostgreSQL. Esperar sus healthchecks. MLflow sirve los experimentos; backend carga el modelo local y consulta el catálogo.
6. Abrir en el navegador `http://127.0.0.1:8000/ready`. Debe responder correctamente e indicar disponibilidad. Una página Swagger cargada por sí sola no comprueba datos/modelo.
7. Iniciar `amazon-prime-analytics-frontend-1`. Su configuración espera que backend esté iniciado, pero para exponer esperar además su disponibilidad real. No tiene healthcheck propio: confirmar Nginx en **Logs** y cargar `http://127.0.0.1:3000` hasta ver los datos.
8. Abrir Swagger `http://127.0.0.1:8000/docs` y MLflow `http://127.0.0.1:5000`. Si un contenedor muestra starting, esperar unos 30–120 segundos según el servicio y revisar Logs. No pulsar Play/Restart repetidamente ni reentrenar por una espera de UI.

| Contenedor real | Función | ¿Debe iniciarse para utilizar la aplicación? | Dependencias |
|---|---|---|---|
| `amazon-prime-analytics-postgres-1` | Catálogo consultado por API; bases separadas de metadatos | Sí | Volumen/base ya inicializados |
| `amazon-prime-analytics-backend-1` | FastAPI, analítica e inferencia local | Sí | PostgreSQL healthy; catálogo y modelo publicado válidos |
| `amazon-prime-analytics-frontend-1` | React servido por Nginx | Sí | Backend; los datos y la predicción llegan desde la API |
| `amazon-prime-analytics-mlflow-1` | Experimentos y registro de modelos | Recomendado en la defensa para MLOps; opcional para consultar e inferir con el modelo local ya publicado | PostgreSQL healthy y artefactos persistidos |
| `amazon-prime-analytics-namenode-1` / `amazon-prime-analytics-datanode-1` | Metadatos y bloques HDFS | No; solo etapa Big Data/Hive/Airflow correspondiente | NameNode healthy antes del DataNode |
| `amazon-prime-analytics-spark-master-1` / `amazon-prime-analytics-spark-worker-1` | Coordinación y ejecución Spark | No; etapa de procesamiento | Worker necesita Master |
| `amazon-prime-analytics-metastore-1` / `amazon-prime-analytics-hiveserver2-1` | Metadatos Hive y consultas SQL sobre HDFS | No; etapa Hive | PostgreSQL, metastore y HDFS disponibles |
| `amazon-prime-analytics-airflow-init-1` | Migra metadatos y prepara usuario | No mantener encendido; es una tarea de inicialización | PostgreSQL healthy; finaliza con código 0 |
| `amazon-prime-analytics-airflow-scheduler-1` | Programa/ejecuta tareas del DAG | No para consultar historia; sí para ejecutar el flujo completo | Inicialización terminada y dependencias de cada etapa |
| `amazon-prime-analytics-airflow-webserver-1` | Interfaz de historial Airflow | Opcional para inspección preparada | Base de metadatos inicializada; A6 permite abrirlo sin scheduler |
| Tareas `etl` / `training` | Procesos puntuales, no servidores | No para abrir la aplicación | Fuente/Parquet y servicios de su etapa |

Compose declara **15 servicios**, pero el número de filas visibles depende de qué se haya creado. ETL y training se ejecutan normalmente con `run --rm`: reciben nombres temporales, por ejemplo `amazon-prime-analytics-etl-run-…`, y se retiran al terminar. No buscar obligatoriamente `etl-1` o `training-1`. Un `airflow-init` Exited (0), o un Job Completed, **terminó correctamente**; Exited con código distinto de cero requiere revisar el log. Un servidor persistente detenido significa que su interfaz no estará disponible.

**¿Puedo pulsar Play del grupo?** Puede iniciar todos los contenedores existentes del grupo, incluidos HDFS, Spark, Hive, Airflow e inicializadores creados antes. Docker Desktop no aplica la selección ligera de perfiles de este procedimiento ni la coordinación por etapas del controlador. No confiar en ese botón para garantizar orden de dependencias, readiness, creación, compilación o entrenamiento coordinado. Preferir las cuatro filas ligeras o A3. Dejar detenidas las tareas y los servicios pesados fuera de su demostración.

### A3. Método A: inicio ligero por comandos

Requisitos: Docker disponible, contenedores/imágenes y datos/modelo preparados. Si nunca existió el perfil Minikube, **omitir StopKubernetes**. Si existen servicios pesados activos, detenerlos primero.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics` definida al inicio.

~~~powershell
./scripts/deployment/Run-Stage.ps1 StopKubernetes
docker compose --profile '*' stop namenode datanode spark-master spark-worker metastore hiveserver2 airflow-scheduler airflow-webserver
docker compose --profile ml up -d postgres mlflow backend frontend
Invoke-RestMethod http://127.0.0.1:8000/ready
docker compose --profile '*' ps
~~~

- `StopKubernetes` detiene únicamente el perfil propio si existe; conserva sus PVC.
- `stop …` libera memoria de los servicios listados. No inicia tareas ni borra datos.
- `up -d postgres mlflow backend frontend` selecciona los cuatro servicios, habilita el perfil ml y puede crear sus contenedores si faltan a partir de imágenes disponibles. No incluye `--build`, ETL ni entrenamiento. No soluciona datos/modelos faltantes.
- `Invoke-RestMethod` debe recibir un estado listo. Si falla durante el arranque, esperar y consultar Logs o el bloque siguiente; repetir únicamente la consulta cuando el backend esté disponible.
- `ps` permite comprobar nombres, estados, healthchecks y puertos. Frontend no declara healthcheck; comprobarlo en el navegador.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`. Consultas de diagnóstico, sin reconstrucción.

~~~powershell
docker compose logs --tail 40 postgres backend mlflow frontend
Invoke-RestMethod http://127.0.0.1:8000/ready
~~~

Si persiste 503, revisar catálogo, puntero `machine-learning/artifacts/published.json` y los artefactos a los que apunta. No fabricar un modelo ni cambiar credenciales. Abrir después frontend 3000, Swagger 8000/docs y MLflow 5000.

### A4. Método B: script Web, para preparación y validación

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`. Ejecutar fuera de la exposición cuando se quiera preparar/validar.

~~~powershell
./scripts/deployment/Run-Stage.ps1 Web
~~~

El wrapper inicializa la configuración local y puede crear `.env` si falta; si detecta Minikube activo, lo detiene. La etapa detiene HDFS/Spark/Hive/Airflow, inicia PostgreSQL/MLflow y ejecuta `up --build` para backend/frontend. Espera la API y el frontend, guarda respuestas JSON de API, realiza una predicción y ejecuta Playwright. **Puede reconstruir imágenes y reemplazar evidencias/reportes.** Comprueba indirectamente catálogo y modelo al esperar `/ready` y consultar endpoints; no ejecuta por sí misma ETL ni entrenamiento. Se puede usar para preparar el sistema, pero no es necesario repetirla cada día: A2/A3 bastan para abrir una publicación preparada.

### A5. Método C: Minikube preparado y límites del botón Play

**Play de `prime-analytics`** inicia el contenedor que aloja el nodo. Dentro pueden recuperar kubelet/plano de control y reconciliarse pods cuyo estado deseado siga activo. Eso no garantiza que todos estén Ready, que la memoria alcance, que estén las imágenes correctas o que el montaje del proyecto siga operativo. Los PVC persisten si no se eliminan los recursos y su almacenamiento; iniciar el nodo no verifica su contenido. Tampoco crea los reenvíos de puertos de Windows. **No equivale a desplegar y comprobar la aplicación completa.**

Para acceder tras un arranque gráfico, utilizar el controlador preparado en lugar de suponer que basta con abrir el navegador.

Terminal: PowerShell de VS Code, **terminal 1**, ubicada en la raíz `amazon-prime-analytics`.

~~~powershell
./scripts/deployment/Run-Stage.ps1 KubernetesWeb
~~~

Requiere Docker, `.tools/minikube.exe`, `.tools/kubectl.exe`, configuración/credenciales correctas, imágenes locales ya construidas y PVC del clúster ya preparados con datos/modelo. Si falta esa preparación, C1/C8 requieren tiempo adicional. El comando:

1. Detiene **todos los servicios Compose** y comprueba que no queden activos.
2. Inicia el perfil `prime-analytics` con 2 CPU y 4 GiB y montaje del proyecto en `/project`.
3. Pausa cargas propias antes de comprobar/importar imágenes; aplica configuración, secretos desde `.env` y manifiestos. No mostrar los secretos en pantalla.
4. Recupera PostgreSQL y la aplicación ligera; deja los componentes pesados detenidos/escalados a cero. No vuelve a ejecutar ETL ni entrenamiento en esta modalidad.
5. Abre reenvíos IPv4: `3000 → frontend:80`, `8000 → backend:8000`, `5000 → mlflow:5000`; espera las tres interfaces. Puede actualizar logs de despliegue y reaplicar recursos, por lo que no es una simple lectura del estado.
6. **Mantener abierta terminal 1**: sostiene los reenvíos. Ctrl+C los cierra, pero el nodo y sus recursos pueden continuar activos.

Terminal: PowerShell de VS Code, **terminal 2**, ubicada en la raíz `amazon-prime-analytics`. Inspección del contexto propio.

~~~powershell
.tools/minikube.exe profile list
.tools/minikube.exe status -p prime-analytics
.tools/kubectl.exe --context=prime-analytics get nodes
.tools/kubectl.exe --context=prime-analytics -n prime-analytics get pods
.tools/kubectl.exe --context=prime-analytics -n prime-analytics get deployments,statefulsets
.tools/kubectl.exe --context=prime-analytics -n prime-analytics get services
.tools/kubectl.exe --context=prime-analytics -n prime-analytics get pvc
.tools/kubectl.exe --context=prime-analytics -n prime-analytics get jobs
~~~

Buscar nodo Ready, pods web Ready, PVC Bound y Jobs completados cuando existan. Deployments de cómputo a cero son esperables fuera de su etapa; no significa que todo el despliegue falló. Los manifiestos propios incluyen PostgreSQL, HDFS, Spark, Hive, Airflow, MLflow, API/frontend y Jobs de datos/entrenamiento; no deben ejecutarse todos simultáneamente.

Abrir las mismas URLs 3000, 8000/docs y 5000 con los reenvíos activos. `KubernetesWeb` no promete abrir Airflow, NameNode, Hive o Spark por esos tres puertos.

Para regresar: cerrar reenvíos con Ctrl+C en terminal 1; en otra PowerShell en la raíz ejecutar `StopKubernetes` y luego el inicio ligero A3. Para cambiar de Compose a Kubernetes, el controlador ya detiene Compose: no pulsar después Play del grupo. El arranque preparado registrado tardó **221,812 s, unos 3 min 42 s**, con imágenes ya importadas; no es una promesa para el equipo actual ni cabe en los 55 segundos de la diapositiva 13.

### A6. Airflow solo para consultar historia

Con PostgreSQL activo y metadatos/usuario ya inicializados, abrir únicamente el webserver, sin scheduler ni inicializador.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`.

~~~powershell
docker compose --profile airflow up -d --no-deps airflow-webserver
~~~

Abrir `http://127.0.0.1:8080`. Usuario existente `admin`; consultar privadamente `AIRFLOW_ADMIN_PASSWORD` en `.env` desde VS Code, cerrar esa pestaña antes de compartir pantalla. Si los metadatos nunca se inicializaron, este acceso no basta: preparar Airflow fuera del cronómetro. Consultar historia no dispara nuevos DAGs. Un webserver aislado no puede ejecutar todo el pipeline.

### A7. Comparación de métodos y preparación de pantalla

| Método | Cuándo utilizarlo | Requisitos previos | ¿Construye imágenes? | ¿Ejecuta pruebas? | Qué mostrar |
|---|---|---|---|---|---|
| Docker Desktop, cuatro filas | Apertura cotidiana gráfica | Todo ya creado/publicado | No | No | Running/healthy, /ready, aplicación |
| A · Compose ligero | Apertura cotidiana reproducible | Docker, imágenes, datos y modelo válidos | No incluye build | No | Cuatro servicios y URLs |
| B · Web | Preparación y validación | Fuente/configuración, Docker, dependencias y publicación | Sí, backend/frontend con --build | Sí, navegador y consultas API | Logs, readiness y reportes actualizados |
| C · KubernetesWeb | Mostrar alternativa Kubernetes preparada | Herramientas/imágenes/PVC propios y memoria | No construye; compara/importa imágenes | No repite la batería de pruebas | Nodo/pods/PVC y app con reenvíos |
| Play del nodo Minikube | Encender su contenedor existente | Nodo previamente creado | No | No | Solo demuestra que el contenedor arrancó; completar con A5 |

Antes de la defensa: abrir Word `docs/informe/Informe_Amazon_Prime.docx`, PowerPoint `deliverables/Defensa_Amazon_Prime.pptx` y el guion. Dejar el frontend, Swagger y MLflow precargados; opcionalmente Airflow solo webserver. Preparar archivos exactos de B2 en pestañas VS Code. No mostrar `.env`, secretos ni variables de entorno. Los entregables de revisión son el DOCX y el PPTX; no utilizar un PDF o un ZIP definitivo. No ejecutar generadores de documentos/empaquetado, que podrían sobrescribir estas correcciones o recrear entregables retirados.

## Parte B. Recorrido principal: 15 minutos

Solo se mantienen los cuatro servicios ligeros, y opcionalmente el webserver Airflow. Minikube, HDFS, Spark, Hive y scheduler quedan detenidos. Se muestran **evidencias anteriores** de las tecnologías pesadas. Toda preparación, reconstrucción o procesamiento termina antes del cronómetro.

### B1. Orden de exposición y acciones en vivo

| Tiempo | Responsable / diapositivas | Acción concreta | Resultado que explicar |
|---|---|---|---|
| 0:00–3:00 | Jhair · 1–3 | PowerPoint; perfil del dataset ya abierto en VS Code | Problema/objetivo, 9.668 × 12, distribución y seis fases CRISP-DM |
| 3:00–6:00 | Hernan · 4–6 | Diagramas en diapositivas; cambiar a Docker Desktop y tres evidencias preseleccionadas | Flujo C4/ETL y HDFS/Spark/Hive registrados, sin arrancarlos |
| 6:00–9:00 | Sebastián · 7–9 | Métricas, matriz y MLflow ya cargado; si no carga, esquema y JSON guardados | Particiones, algoritmo, resultados y trazabilidad de Compose |
| 9:00–9:45 | Miguel · 10 | Airflow con run seleccionado o success.json/log ya abierto | ETL dispara el entrenamiento exacto; no lanzar un DAG |
| 9:45–10:20 | Miguel · 11 | Swagger: GET summary; mostrar contrato POST sin enviarlo | HTTP 200, total y esquema; la predicción se hace una sola vez en frontend |
| 10:20–12:00 | Miguel · 12 | Recorrido de 100 s de B3 | Consulta, filtros, inferencia, versión y procesamiento |
| 12:00–12:55 | Rudy · 13 | acceptance.json y resources-final.log ya seleccionados | Kubernetes previamente validado, PVC propios y Jobs |
| 12:55–13:50 | Rudy · 14 | Reportes XML/JSON y mediciones en pestañas preparadas | Pruebas, bytes, consultas y latencia son medidas distintas |
| 13:50–15:00 | Rudy · 15 | Volver a conclusiones de PowerPoint | Objetivos cubiertos y límites; cerrar a tiempo |

Durante el recorrido principal **no se ejecuta ningún comando de arranque, ETL, entrenamiento, despliegue ni pruebas**. Puede utilizarse una consulta de estado ya preparada, pero Docker Desktop y los reportes evitan escribir comandos bajo presión. Las únicas solicitudes activas son las consultas de Swagger/frontend y la predicción del formulario.

### B2. Cómo abrir las evidencias y qué señalar

En VS Code, con el proyecto abierto: **Ctrl+P → pegar la ruta relativa exacta → Enter**. Después **Ctrl+F** para el campo indicado y cerrar la búsqueda. Preparar esto antes de la charla. Para imágenes: Explorador de archivos → entrar en la carpeta del proyecto → seguir la ruta → doble clic; también se previsualizan en VS Code. Las interfaces HTTP se abren en el navegador. No leer logs completos durante la defensa.

| Tecnología | Archivo o interfaz exactos | Cómo abrirlo y qué buscar | Qué demuestra |
|---|---|---|---|
| Dataset | `evidence/01-dataset/profile.json` | VS Code Ctrl+P; localizar conteos de filas/columnas y tipos | Fuente histórica de 9.668 filas, 12 columnas; Movie 7.814 y TV Show 1.854 |
| ETL final | `data/processed/etl_metrics.json` | VS Code; processed=9668, rejected=0, total_seconds, csv_bytes y parquet_bytes | 26,809 s y reducción 44,35 %; los cero duplicados se comprueban con IDs únicos en consistency.log |
| HDFS | `evidence/03-hdfs/files.log`, `sizes.log`, `report.log` | VS Code; /amazon-prime/raw, processed/catalog; Live datanodes (1), bloques | Archivos distribuidos en HDFS con un DataNode; no alta disponibilidad |
| Spark | `evidence/04-spark-etl/run-1.log`, `run-2.log`, `metrics.json` | VS Code; buscar application, spark:// y 9668; comparar dos ejecuciones | Ejecución Spark distribuida e idempotencia documentada |
| Hive | `evidence/05-hive/results.json` | VS Code; abrir queries, sql, rows, seconds; seleccionar consulta por type | Movie 7.814 / TV Show 1.854; 13 sentencias incluyen preparación y diez consultas analíticas |
| PostgreSQL | `evidence/07-postgresql/consistency.log` y `persistence.log` | VS Code; ir al JSON final: postgresql_count, unique_ids, source_versions | 9.668 filas/IDs únicos, una fuente; persistencia tras reinicio registrado |
| Airflow Compose | `evidence/08-airflow/success.json` | VS Code; mostrar runs, dag, run_id y state success | Tres ejecuciones exitosas; identificar el hijo concreto, no cualquier ML reciente |
| Tarea Spark del DAG | `evidence/08-airflow/amazon_prime_etl_pipeline-validation__20261205T205624-spark_clean_parquet_postgres.log` | VS Code; buscar resultado final/9668/application | Spark se ejecutó dentro de la tarea, no solo se dibujó el DAG |
| Enlace ETL → ML | `evidence/08-airflow/amazon_prime_etl_pipeline-validation__20261205T205624-trigger_training.log` | VS Code; localizar identificador del run disparado y compararlo con success.json | Encadenamiento al ML manual__2026-12-05T20:58:41.976888+00:00 |
| Airflow Kubernetes | `evidence/13-kubernetes/amazon_prime_etl_pipeline-browser.png` | Imagen: señalar dos éxitos y un fallo histórico | Captura del clúster; no es Compose ni una ejecución actual |
| Modelo | `evidence/09-machine-learning/metrics.json` y `split-verification.json` | VS Code; algoritmo, particiones y métricas; matriz en diapositiva 8/informe Figura 21 | 9.068 elegibles, 7.254 entrenamiento, 1.814 prueba, 18 clases |
| Registro/recuperación | `evidence/10-mlflow/recovery.json` | VS Code; uri, version, samples=10, same_predictions=true | Pipeline registrado recuperado y predicciones coincidentes |
| Versión API | `evidence/11-fastapi/api_v1_model_info.json` | VS Code; version, mlflow_model_uri, registry_version, publication_gate | Relación documental entre versión local, run y registro 7 |
| Kubernetes | `evidence/13-kubernetes/acceptance.json` | VS Code; integral=true, isolated_storage=true, pending=[], hashes antes/después | Flujo integral anterior y almacenamiento independiente; Compose conservado |
| Recursos Kubernetes | `evidence/13-kubernetes/resources-final.log` | VS Code; secciones pods, services, PVC Bound y Jobs | Recursos reales de la validación; algunos cómputos pueden quedar a cero |
| Tiempo de inicio | `evidence/13-kubernetes/prepared-demo.json` | VS Code; startup_seconds aproximadamente 221,812 | Tiempo histórico de inicio preparado, fuera de los 55 s |
| Pruebas Python/Spark/integración | `evidence/14-testing/unit.xml`, `spark-unit.xml`, `integration.xml` | VS Code; atributos tests/failures/errors/skipped de testsuite | 20 / 3 / 4, sin fallos, errores u omitidas |
| Frontend | `evidence/14-testing/vitest.xml` | VS Code; tests=1 y failures=0 | Prueba unitaria frontend guardada |
| Navegador | `evidence/14-testing/playwright.json` y `evidence/13-kubernetes/playwright.json` | VS Code; stats.expected=2, unexpected=0 | Los mismos dos casos en ambos despliegues; cuatro ejecuciones, no cuatro casos distintos |
| Almacenamiento/consulta | `evidence/15-performance/storage_queries.json` | VS Code; bytes, cinco muestras, medias y medianas CSV/Parquet | 44,35 % menos bytes; aproximadamente 33,8 % menos tiempo medio de consulta entre formatos |
| API | `evidence/15-performance/api.json` | VS Code; tres endpoints, 30 peticiones cada uno, errores y p95 | 90 peticiones secuenciales IPv4 sin errores; no prueba de carga concurrente |

El reporte `evidence/16-delivery/verification.json` conserva una auditoría de empaquetado anterior: sus cifras de páginas/diapositivas pertenecen a documentos previos. Las **21 comprobaciones operativas** no son el número de casos de prueba ni una validación de la paginación actual. No presentar sus antiguos conteos de entregables como los actuales.

### B3. Frontend: una sola demostración de 100 segundos

Requisitos: PostgreSQL/backend/frontend disponibles, más MLflow si se muestra MLOps. Navegador en `http://127.0.0.1:3000`, zoom normal, ventana amplia. Antes del cronómetro comprobar que el menú permite Resumen, Catálogo, Análisis, Predicción, Modelo y Procesamiento. Tener copiado el ejemplo y una pestaña de respaldo del formulario preparada, sin enviar todavía la predicción.

| Segundos | Qué seleccionar y hacer | Qué debe aparecer / qué demuestra |
|---|---|---|
| 0–10 | Abrir **Resumen**, sin filtros | 9.668 contenidos, 7.814 películas, 1.854 series; indicadores procedentes de API |
| 10–35 | **Catálogo** → buscar `Love` → Tipo `Movie` (puede verse Película) → Género `Drama`. En una fila pulsar **Ver detalle**, leer título/año/clasificación, cerrar y **Limpiar filtros** | Filtros combinados, resultados y detalle real. No prometer un título si cambió la ordenación |
| 35–45 | **Análisis** → señalar distribución por tipo/género/año | Describe oferta histórica; no audiencia, demanda ni usuarios |
| 45–75 | **Predicción** → Tipo Movie/Película, Año 2020, Géneros `Drama, Comedy`; pegar descripción de abajo → **Estimar clasificación** | Categoría, probabilidades, versión y aviso académico. Tomar valores de la respuesta, sin forzar una categoría memorizada |
| 75–90 | **Modelo** → señalar métricas y matriz | Accuracy 35,34 %, precision macro 27,85 %, recall macro 36,06 %, F1 macro 29,80 %; errores por clase |
| 90–100 | **Procesamiento** → mostrar conteos y publicación | Estado consultado de publicación; la pantalla no certifica sola que HDFS/Spark/Hive estén activos |

Descripción exacta: **A family reunites after a long journey across the country.**

Las probabilidades deben interpretarse como estimaciones del modelo, no como clasificación oficial. Si la API falla, explicarlo y abrir las figuras/capturas existentes identificándolas como anteriores; no gastar el bloque reiniciando servicios.

## Parte C. Demostración técnica completa, fuera del cronómetro

Cada procedimiento siguiente permite una comprobación adicional. No activar todas las etapas juntas. Los comandos que procesan, entrenan, prueban o validan pueden sobrescribir resultados; ejecutarlos solo cuando se solicite una repetición real, nunca para simplemente abrir un reporte.

### C1. Preparación completa y cambio de etapas

Requisitos: Docker, espacio/memoria y fuente canónica `data/raw/amazon_prime_titles.csv` con licencia; SHA-256 `ba54b448affd40f0813e470365b6860e647aead3a51e9196b93205eb0f031e8f`. Conservar `.env` asociado a los volúmenes, sin exhibirlo. Confirmar que existen `data/processed/catalog.parquet` y `machine-learning/artifacts/published.json` para el inicio cotidiano.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`. Secuencia completa de preparación; detenerse y resolver cualquier error antes del siguiente comando.

~~~powershell
./scripts/setup/Prepare-Environment.ps1
./scripts/setup/Initialize.ps1
./scripts/deployment/Run-Stage.ps1 Build
./scripts/deployment/Run-Stage.ps1 Data
./scripts/deployment/Run-Stage.ps1 Hive
./scripts/deployment/Run-Stage.ps1 Airflow
./scripts/deployment/Run-Stage.ps1 Web
~~~

| Etapa | Qué hace / qué puede cambiar | Cambio de servicios |
|---|---|---|
| Prepare / Initialize | Prepara herramientas/dependencias faltantes y configuración local | No reemplazar credenciales de una instalación existente |
| Build | Construye imágenes del proyecto | No procesa por sí solo el catálogo |
| Data | Ingesta, dos ETL, publicación, comprobaciones, pruebas Spark y mediciones de almacenamiento | Detiene cargas anteriores; inicia PostgreSQL/HDFS/Spark |
| Hive | Metastore/HS2, consultas y resultados | Se ejecuta después de Data con HDFS disponible; detiene Spark para liberar memoria |
| Train, si se pide de forma independiente | Entrena, evalúa/registra/publica y comprueba el modelo; necesita Parquet | Detiene HDFS/Spark/Hive; inicia MLflow/PostgreSQL |
| Airflow | Ejecuta ML, ETL y el ML disparado mediante coordinación por etapas | Requiere scheduler y dependencias; controla memoria durante tareas |
| Web | Construye API/frontend y valida navegador/API | Detiene cargas pesadas y deja la aplicación ligera |

No es necesario ejecutar Train antes de Airflow en esa secuencia: Airflow ya entrena. Un servicio pesado detenido conserva su volumen. Una inicialización terminada con código 0 no debe dejarse en ejecución artificialmente.

### C2. HDFS y Spark: inspección sin repetir ETL

Con fuente/Parquet ya persistidos, se pueden iniciar los servicios de lectura/inspección sin ejecutar Data. Detener primero Minikube con A5 si estuviera activo.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`.

~~~powershell
docker compose --profile '*' stop backend frontend mlflow airflow-scheduler airflow-webserver metastore hiveserver2
docker compose --profile data up -d postgres namenode datanode spark-master spark-worker
docker compose --profile '*' ps
~~~

**HDFS:** navegador `http://127.0.0.1:9870` → **Utilities → Browse the file system** → `/amazon-prime`. Abrir `raw` y el archivo `amazon_prime_titles.csv`; volver y abrir `processed/catalog` para ver particiones Parquet. Mostrar nombres, tamaños y bloques; no editar/subir archivos desde la UI.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`. Consultas HDFS de lectura.

~~~powershell
docker compose exec -T namenode hdfs dfs -ls -R /amazon-prime
docker compose exec -T namenode hdfs dfs -du -h /amazon-prime
docker compose exec -T namenode hdfs dfsadmin -report
docker compose exec -T namenode hdfs fsck /amazon-prime -files -blocks -locations
~~~

La salida debe permitir localizar CSV y Parquet, DataNode vivo y ubicación de bloques. La evidencia guardada registra **un DataNode y replicación 1**: demuestra uso de HDFS, no tolerancia a perder el único nodo. Si los servicios están detenidos, abrir files.log/sizes.log/report.log de B2, señalando que son resultados anteriores.

**Spark:** navegador `http://127.0.0.1:8081` → sección **Workers** → comprobar worker **ALIVE**, un core y memoria asignada. La sección Applications muestra únicamente las aplicaciones que conoce este Master desde su inicio. **No hay Spark History Server**: tras reiniciarlo no pedir un historial de ETL pasados que ya no conserva. Para probar ejecuciones anteriores, abrir run-1.log/run-2.log y metrics.json de B2.

En VS Code abrir `etl/src/pipeline.py` para el encadenamiento y `etl/src/cleaning.py` para transformaciones. Señalar validación de esquema, limpieza, duración/géneros/países y escritura, sin leer todo el código. Abrir `data/processed/etl_metrics.json` para processed=9668, rejected=0, total_seconds=26,809 y tamaños. Mostrar IDs únicos en consistency.log para comprobar que no se duplicó la carga. El tiempo final del DAG no tiene que ser idéntico al de las dos corridas previas: identificar la ejecución de cada archivo.

### C3. Hive: consulta SQL real o evidencia guardada

Requiere PostgreSQL, NameNode/DataNode con Parquet publicado, metastore y HiveServer2. Preparar después de Data, con HDFS aún activo; Hive detiene Spark para liberar memoria. Este comando ejecuta la etapa de consultas y actualiza resultados.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`. Fuera del cronómetro.

~~~powershell
./scripts/deployment/Run-Stage.ps1 Hive
~~~

Esperar disponibilidad del metastore y HS2. En la misma PowerShell, raíz `amazon-prime-analytics`, ejecutar una consulta de lectura mediante **Beeline**:

~~~powershell
docker compose exec -T hiveserver2 beeline -u 'jdbc:hive2://localhost:10000/;auth=noSasl' -n root --force=false -e 'SELECT type,count(*) FROM amazon_prime_analytics.catalog GROUP BY type;'
~~~

Esperado: **Movie 7814, TV Show 1854**, total 9668; el orden de filas puede variar. Abrir en VS Code `infrastructure/hive/queries/catalog.sql`, que contiene las diez consultas analíticas y sus preparaciones. Si Hive está detenido, abrir `evidence/05-hive/results.json` y mostrar sql/rows/seconds de esa agrupación. `http://127.0.0.1:10002` es la **UI de estado HiveServer2**, no un editor SQL: no buscar allí un botón para ejecutar consultas.

### C4. PostgreSQL: disponibilidad, catálogo y persistencia

Contenedor `amazon-prime-analytics-postgres-1`. La API consulta la base `catalog`; PostgreSQL también aloja metadatos separados de otras tecnologías. Con el servicio iniciado por A2/A3, usar consultas locales sin escribir contraseñas en la pantalla.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`. Solo lectura.

~~~powershell
docker compose exec -T postgres pg_isready -U catalog -d catalog
docker compose exec -T postgres psql -U catalog -d catalog -c "SELECT count(*) AS total, count(DISTINCT show_id) AS ids_unicos FROM contents;"
~~~

Esperar accepting connections y **9668 / 9668**. Relacionar ese total con `GET /api/v1/analytics/summary` y Resumen del frontend. No consultar las tablas privadas de metadatos ni modificar datos. Sin servicio activo, mostrar los JSON finales de consistency.log/persistence.log (B2), que documentan cantidad, IDs únicos y conservación tras un reinicio anterior.

### C5. Airflow: localizar run, tarea, log y entrenamiento hijo

Para **historia**, iniciar solo webserver como A6. Navegador `http://127.0.0.1:8080`, iniciar sesión privadamente. No pulsar Trigger DAG ni alterar estados al enseñar una corrida anterior.

1. En **DAGs**, abrir primero `amazon_prime_etl_pipeline`.
2. Seleccionar **Grid** o **Graph** y el run **`validation__20261205T205624`**. Buscar por run_id, no solo por hora: la UI puede usar UTC u otra zona.
3. Elegir la tarea `spark_clean_parquet_postgres` → **Logs** → intento correspondiente; señalar ejecución Spark y resultado, no solo el recuadro verde.
4. Volver al mismo run; elegir `hive_external_queries` para las consultas y `trigger_training` → **XCom**. Localizar `trigger_run_id`.
5. Abrir `amazon_prime_ml_training` → seleccionar exactamente **`manual__2026-12-05T20:58:41.976888+00:00`** → tarea `cross_validate_evaluate_register_publish` → Logs. Relacionar entrenamiento, evaluación y publicación.
6. Comparar con `evidence/08-airflow/success.json`: contiene ese ETL, su ML hijo y el ML previo `validation__20261205T205502`, los tres en success.

ETL: `validate_original → upload_hdfs → spark_clean_parquet_postgres → hive_external_queries → validate_publication → trigger_training`. ML: `check_processed_data → cross_validate_evaluate_register_publish → verify_published_inference`. Airflow coordina las herramientas; no sustituye a Spark/Hive.

Si la UI no está disponible, usar los archivos exactos de B2. La captura `evidence/13-kubernetes/amazon_prime_etl_pipeline-browser.png` es **Kubernetes**, incluye un fallo histórico y dos éxitos posteriores; no presentarla como una captura actual de Compose.

Para **ejecutar nuevos DAGs**, preparar imágenes/fuente y usar el controlador, que inicia scheduler y dependencias y coordina las etapas. Esta operación vuelve a procesar/entrenar y actualiza evidencias.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`. Solo con tiempo adicional y repetición solicitada.

~~~powershell
./scripts/deployment/Run-Stage.ps1 Airflow
~~~

No basta encender el webserver ni pulsar Trigger con el scheduler detenido. No marcar tareas exitosas manualmente para completar la demostración.

### C6. Modelo y MLflow: métricas, parámetros y vínculo de publicación

Para reentrenar por separado, requiere Parquet ya publicado y configura la etapa ML deteniendo JVM pesadas. **No hace falta para abrir la aplicación ni para consultar experimentos anteriores.**

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`. Solo cuando se solicite repetir el entrenamiento.

~~~powershell
./scripts/deployment/Run-Stage.ps1 Train
~~~

Para inspección utilizar PostgreSQL + MLflow ya iniciados por A2/A3, navegador `http://127.0.0.1:5000`:

1. **Experiments** → seleccionar **`amazon-prime-audience`**, no quedarse en Default.
2. Abrir el run **`bd4a52690e90408a89cc5b53f70ea140`** de la publicación Compose. En **Parameters/Params** mostrar C=3 y semilla 42; en **Metrics** mostrar test_accuracy, test_f1_macro y validation_f1_macro. Separar métricas de validación que seleccionan de prueba que evalúa.
3. **Models** → buscar **`amazon-prime-audience`** → **versión 7** → abrir su **Source Run** y comprobar que coincide con el run anterior.
4. En Swagger GET `/api/v1/model/info` o en la pantalla Modelo, comparar la versión local **`20261205T205919Z-754e3687`**, `mlflow_model_uri` con `runs:/bd4a52690e90408a89cc5b53f70ea140/pipeline`, `registry_version=7` y el hash. El número 7 no es el nombre de la carpeta local.
5. Abrir recovery.json: `samples=10` y `same_predictions=true` demuestran la recuperación anterior del pipeline, además de su registro. La API infiere con el artefacto local validado; no depende de consultar MLflow en cada predicción.

Si aparece solo la barra superior, esperar que terminen los indicadores de carga, comprobar servicio/URL y recargar una vez. Verificar que realmente haya filas, run, parámetros o métricas **antes** de mostrar o capturar. Si Models no carga, utilizar el experimento/run y los metadatos guardados; no crear experimentos ni registrar modelos para llenar la pantalla.

**Respaldo documental actual:** Figura 14 y diapositiva 9 contienen un esquema de elaboración propia, no una interfaz simulada. Las capturas guardadas de MLflow no mostraban de forma válida la publicación; el servicio no estaba disponible durante la corrección y no se inició. Posteriormente, con el servicio ya disponible, obtener una captura real de Experiments → run y de Models → versión 7, con métricas/parámetros legibles y carga concluida. Esa captura queda pendiente; el esquema y recovery/model_info permiten explicar los resultados existentes.

### C7. Swagger y API REST: consulta y predicción

Requiere backend/PostgreSQL y publicación válidos. Navegador `http://127.0.0.1:8000/docs`.

1. Abrir **GET /ready** → **Try it out → Execute**. Mostrar HTTP **200** y disponibilidad. HTTP 503 significa indisponibilidad controlada de alguna dependencia/modelo; no lo presentar como listo.
2. Abrir **GET /api/v1/analytics/summary** → Try it out → Execute. Mostrar HTTP 200 y total 9668 sin filtros.
3. Abrir **GET /api/v1/contents** → Try it out → escribir `q=Love`, `type=Movie`, `genre=Drama` y `page_size=5` → Execute. Mostrar total e items con IDs/títulos; usar un ID devuelto para consultar su detalle si se solicita.
4. Abrir **POST /api/v1/predict** y mostrar el contrato. En la defensa principal **no enviarlo aquí**, porque la predicción se realiza en frontend. Fuera de ese recorrido, Try it out → reemplazar el cuerpo por el ejemplo siguiente → Execute. Mostrar HTTP 200 y `rating`, `model_version`, `notice` y `probabilities`.
5. Para explicar validaciones, un tipo distinto de Movie/TV Show produce 422; un ID inexistente produce 404. No provocar errores intencionalmente durante los 35 s principales.

Cuerpo JSON para pegar en Swagger; se introduce en el **navegador**, no es un comando de terminal:

~~~json
{
  "type": "Movie",
  "release_year": 2020,
  "listed_in": "Drama, Comedy",
  "description": "A family reunites after a long journey across the country."
}
~~~

Alternativa de consulta desde terminal: PowerShell de VS Code, raíz `amazon-prime-analytics`, con backend disponible.

~~~powershell
Invoke-RestMethod http://127.0.0.1:8000/ready
Invoke-RestMethod http://127.0.0.1:8000/api/v1/analytics/summary
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/contents?q=Love&type=Movie&genre=Drama&page_size=5'
Invoke-RestMethod http://127.0.0.1:8000/api/v1/model/info
~~~

Alternativa de predicción, fuera del recorrido principal: PowerShell de VS Code, raíz `amazon-prime-analytics`.

~~~powershell
$entrada=@{
 type='Movie'; release_year=2020; listed_in='Drama, Comedy'
 description='A family reunites after a long journey across the country.'
}
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/predict -ContentType 'application/json' -Body ($entrada | ConvertTo-Json)
~~~

### C8. Docker Desktop y Kubernetes como demostración técnica

**Docker Desktop:** Containers → expandir `amazon-prime-analytics` → mostrar las cuatro filas ligeras activas y los servicios pesados detenidos. Señalar columna de puertos: PostgreSQL 5432, MLflow 5000, backend 8000, frontend 3000, enlazados a 127.0.0.1. Clic en un contenedor → **Logs**: mostrar arranque saludable; no abrir variables sensibles. En **Images**, filtrar `prime` para identificar imágenes propias. En **Volumes**, filtrar `amazon-prime-analytics` y señalar postgres-data, namenode-data, datanode-data, mlartifacts, airflow-logs. Las carpetas data/modelos son bind mounts, no todos son volúmenes con nombre. No usar papeleras/Delete.

**Kubernetes en vivo:** A5 contiene inicio, terminal que mantiene reenvíos y consultas de nodo/pods/deployments/services/PVC/Jobs. Con terminal 1 abierta, utilizar terminal 2 para logs. Primero listar Jobs y confirmar su nombre; los Jobs de etapas pueden llamarse seed-data, ingest, etl, hive-queries, training o airflow-init y no todos deben permanecer presentes.

Terminal: PowerShell de VS Code, terminal 2. Ubicación: raíz `amazon-prime-analytics`. Ejemplo de lectura si `job/etl` aparece en get jobs.

~~~powershell
.tools/kubectl.exe --context=prime-analytics -n prime-analytics logs job/etl --tail=30
.tools/kubectl.exe --context=prime-analytics -n prime-analytics get events --sort-by=.lastTimestamp
~~~

Mostrar Ready/Bound/Completed según el tipo de recurso, un log real y frontend/Swagger/MLflow accesibles por reenvío. Un YAML por sí solo no prueba ejecución. Si hace falta **preparar/validar integralmente** Kubernetes desde sus fuentes e imágenes, reservar tiempo para el siguiente controlador; copia fuente/licencia a almacenamiento propio, procesa/entrena/valida y actualiza evidencias.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`. Preparación técnica adicional, nunca dentro de los 15 minutos.

~~~powershell
./scripts/deployment/Run-Stage.ps1 KubernetesValidate
~~~

Sin iniciar el clúster durante la defensa, abrir acceptance.json, resources-final.log y playwright.json de B2; mostrar integral, aislamiento, hashes iguales de Compose y recursos/Jobs/PVC. Explicar expresamente que se está enseñando la validación anterior.

### C9. Pruebas y mediciones: abrir resultados o repetir con requisitos

Abrir los reportes mediante Ctrl+P de B2. Código de pruebas: `tests` (unitarias), `etl/tests` (Spark), `tests/integration`, `frontend/src/api.test.ts` y `frontend/tests/e2e.spec.ts`. XML muestra tests/failures/errors/skipped; Playwright JSON muestra stats y casos. No se utiliza Allure.

Estos comandos existentes **repiten pruebas y reemplazan reportes**; no ejecutarlos para simplemente enseñar los resultados anteriores.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`. Requiere .venv preparada; para Spark, Docker e imagen ETL; integración/navegador requieren API/frontend con datos y modelo y dependencias frontend/navegadores instalados.

~~~powershell
.venv/Scripts/python.exe -m pytest tests --ignore=tests/integration -q --junitxml=evidence/14-testing/unit.xml
docker compose run --rm --no-deps etl python -m pytest etl/tests -q --junitxml=evidence/14-testing/spark-unit.xml
npm --prefix frontend test -- --reporter=junit --outputFile=../evidence/14-testing/vitest.xml
npm exec --prefix frontend -- playwright test --config frontend/playwright.config.ts
~~~

El controlador siguiente ejecuta las cuatro pruebas de integración con RUN_INTEGRATION=1 y las conexiones configuradas desde .env, además de mediciones y reinicios. Necesita aplicación preparada y modifica resultados. No es un visor. No ejecutar pytest de integración sin ese entorno: se omitiría el módulo y no demostraría las cuatro pruebas.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`. Solo para una nueva validación solicitada.

~~~powershell
.venv/Scripts/python.exe -m scripts.validation.post_web
~~~

Cantidades registradas: **20 unitarias + 3 Spark + 4 integración + 1 Vitest**; dos casos E2E en Compose y esos mismos dos en Kubernetes. Las **21 comprobaciones de auditoría** son controles de cobertura distintos y no deben sumarse como pruebas adicionales.

Mediciones guardadas: almacenamiento **44,35 % menos bytes**, CSV 4.658.324 y Parquet 2.592.252; consulta media CSV 0,702793 s / Parquet 0,465266 s, aproximadamente **33,8 %**, cinco muestras y caché no controlada. Medianas 0,440298 / 0,472760 s: no afirmar una ventaja universal. No es comparación con PostgreSQL ni demuestra el >60 % del ejemplo. API: 30 solicitudes por cada uno de tres endpoints, **90 secuenciales sin errores**, medias 41,03 / 32,13 / 23,82 ms y p95 55,34 / 50,76 / 41,49 ms. Son mediciones locales, no carga concurrente.

### C10. Dificultades y detención segura

| Síntoma | Acción concreta |
|---|---|
| Docker no está disponible | Abrir Docker Desktop y esperar motor; revisar Containers antes de intentar etapas |
| /ready falla o 503 | Ver Logs de PostgreSQL/backend, comprobar catálogo y publicación, esperar healthcheck; no improvisar entrenamiento |
| UI MLflow vacía | Esperar carga/seleccionar experimento correcto; usar JSON/esquema si persiste |
| Historia Spark vacía | Usar run-1/run-2 guardados; no hay History Server |
| Hive tarda | Revisar HDFS/metastore/HS2 y logs; la UI 10002 no ejecuta SQL |
| Kubernetes sin acceso web | Comprobar terminal de reenvíos y estado de nodo/pods/PVC; Play del nodo no basta |
| Memoria insuficiente | Detener la etapa anterior; mantener una alternativa y evitar JVM pesadas junto a ML |
| Credenciales no coinciden con volumen | Conservar/restaurar la configuración correcta; no borrar volúmenes ni reemplazar .env a ciegas |

**Detener desde Docker Desktop:** en Containers, pulsar Stop de `amazon-prime-analytics` o de sus filas activas. Stop conserva contenedores y volúmenes/bind mounts; las URLs dejan de responder. **Delete elimina el contenedor** y puede ofrecer eliminar recursos asociados: no usarlo para cerrar la defensa. No borrar imágenes, redes, volúmenes, PVC ni datos. No seleccionar Netflix. Para Minikube, cerrar primero los reenvíos y preferir StopKubernetes para detener el perfil ordenadamente; Stop de la fila del nodo solo detiene su contenedor y corta todos los pods alojados.

Terminal: PowerShell de VS Code. Ubicación: raíz `amazon-prime-analytics`.

~~~powershell
./scripts/deployment/Run-Stage.ps1 Stop
./scripts/deployment/Run-Stage.ps1 StopKubernetes
~~~

`Stop` detiene todos los perfiles Compose; `StopKubernetes` detiene solo el perfil `prime-analytics`, si existe. Ejecutar el que corresponda o ambos si se quiere cerrar los dos entornos propios. Conservan la persistencia; no incluyen borrado de volúmenes. **No usar limpieza global ni eliminación de almacenamiento para un arranque o cierre normal.**

Para volver a trabajar al día siguiente, repetir A2 o A3. Usar A5 solo para demostrar Kubernetes y regresar después a Compose, con una alternativa activa a la vez.
