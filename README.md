## Datos y reproducibilidad

Fuente: [Amazon Prime Movies and TV Shows, shivamb/Kaggle](https://www.kaggle.com/datasets/shivamb/amazon-prime-movies-and-tv-shows). Licencia declarada por su API: CC0: Public Domain; respuesta conservada en `data/metadata/kaggle_license.json`.

El dataset original se encuentra en `data/raw/amazon_prime_titles.csv`. Si el archivo no está disponible, puede obtenerse desde Kaggle y colocarse en esa ruta sin modificar sus columnas.

La etapa `Data` genera los datos procesados, mientras que `Train` o `Airflow` permiten entrenar y publicar el modelo de Machine Learning.

El repositorio incluye el código fuente, configuraciones de infraestructura, Dockerfiles, manifiestos de Kubernetes, DAGs de Airflow, dependencias, documentación técnica, diagramas y evidencias del sistema.

Las credenciales, entornos virtuales, dependencias instaladas, archivos temporales, modelos entrenados y documentos académicos privados se excluyen mediante `.gitignore`.

### Documentación técnica

- [Guía de presentación y operación](docs/GUIA_PRESENTACION.md).
- [Decisiones técnicas](docs/DECISIONES_TECNICAS.md).
- [Matriz de trazabilidad](docs/MATRIZ_TRAZABILIDAD.md).
- [Contrato de la API](docs/api/CONTRATO.md).
- [Diagramas de arquitectura](docs/architecture).
- [Metodología CRISP-DM](docs/methodology/CRISP_DM.md).
- [Índice de evidencias](evidence/INDICE_EVIDENCIAS.md).
- [Referencias](docs/REFERENCIAS.md).

### Limitaciones

El entorno utiliza un DataNode con replicación 1 y un nodo Minikube, por lo que no proporciona alta disponibilidad.

HBase, Kafka, nube pública y Allure no forman parte de la implementación actual del prototipo.