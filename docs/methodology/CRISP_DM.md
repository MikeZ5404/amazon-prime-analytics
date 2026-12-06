# Aplicación de CRISP-DM
| Fase | Implementación y evidencia |
|---|---|
| Comprensión del negocio | Lectura del documento aprobado; alcance de clasificación de audiencia y análisis histórico. docs/DECISIONES_TECNICAS.md |
| Comprensión de datos | scripts/validation/explore_dataset.py; perfil, nulos, distribuciones y gráficos en evidence/01-dataset |
| Preparación | etl/src: esquema, limpieza con expresiones Spark, normalización, rechazados, Spark SQL, HDFS y exportaciones |
| Modelado | machine-learning/src/train.py: TF-IDF, codificación, escalado dentro del pipeline; Dummy y regresión logística |
| Evaluación | CV de tres pliegues solo en entrenamiento, F1 macro para selección, prueba reservada, métricas por clase y matriz; Pytest y Playwright |
| Despliegue | MLflow, versión con hash, FastAPI, React, Compose y manifiestos Minikube por etapas |

Las filas relacionan metodología e implementación. Los resultados ejecutados están en evidence/ y se verifican mediante los scripts de pruebas y entrega; el README resume las mediciones actuales.

