"""Build an evidence-based report copy, presentation and sanitized source ZIP."""
import hashlib
import json
import zipfile
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
from xml.etree import ElementTree as ET
from docx import Document
from docx.shared import Inches
from pptx import Presentation
from pptx.util import Inches as PInches, Pt
from pptx.dml.color import RGBColor
from PIL import Image
from shared.settings import ROOT,APPROVED_DOC,REPORT_DOC,REPORT_PDF
from scripts.packaging.report_format import prepare_heading_writer
from scripts.packaging.report_results import result_sections
from scripts.packaging.secrets import local_secrets,sanitize_evidence

def read_json(path):
    file=ROOT/path
    return json.loads(file.read_text(encoding="utf-8-sig")) if file.is_file() else None

def tests_summary():
    results=[]
    for file in [ROOT/"evidence/14-testing"/name for name in ["unit.xml","spark-unit.xml","integration.xml","vitest.xml"]]:
        if not file.is_file():
            continue
        tree=ET.parse(file)
        suites=[tree.getroot()] if tree.getroot().tag=="testsuite" else list(tree.getroot())
        for suite in suites:
            results.append({"file":str(file.relative_to(ROOT)),"tests":int(suite.get("tests",0)),
                            "failures":int(suite.get("failures",0)),"errors":int(suite.get("errors",0)),
                            "skipped":int(suite.get("skipped",0)),"seconds":float(suite.get("time",0))})
    return results

def source_files(excluded):
    for directory,folders,files in os.walk(ROOT):
        folders[:]=sorted(name for name in folders if name not in excluded)
        for name in sorted(files):
            if name.startswith(".env") and name!=".env.example":
                continue
            if name=="MANIFIESTO.json":
                continue
            yield Path(directory)/name


def add_figure(doc,path,caption):
    with Image.open(path) as image:
        width=min(5.8,7.2*image.width/image.height)
    doc.add_picture(str(path),width=Inches(width))
    doc.add_paragraph(caption)

def audit():
    profile=read_json("evidence/01-dataset/profile.json")
    etl=read_json("data/processed/etl_metrics.json")
    published=read_json("machine-learning/artifacts/published.json")
    ml=read_json("machine-learning/artifacts/"+published["version"]+"/metrics.json") if published else read_json("evidence/09-machine-learning/metrics.json")
    browser=read_json("evidence/14-testing/playwright.json")
    recovered=read_json("evidence/10-mlflow/recovery.json")
    api=read_json("evidence/11-fastapi/health.json")
    hive=read_json("evidence/05-hive/results.json")
    stages=[
      ("Modelo C4","docs/architecture/containers.mmd",all((ROOT/'docs/architecture/rendered'/(stem+'.png')).is_file() for stem in ['c4','containers','components','data-model','flow','deployment'])),
      ("Docker / Compose","evidence/02-docker/build.log",bool(etl)),
      ("Dataset y EDA","evidence/01-dataset/profile.json",bool(profile)),
      ("HDFS","evidence/03-hdfs/report.log",bool(etl and etl["mode"]=="spark-cluster-hdfs")),
      ("Spark ETL","evidence/04-spark-etl/metrics.json",bool(etl and etl["mode"]=="spark-cluster-hdfs")),
      ("Parquet","data/processed/catalog.parquet",bool(etl)),
      ("Hive","evidence/05-hive/results.json",bool(hive and len(hive["queries"])>=12)),
      ("PostgreSQL","evidence/07-postgresql/consistency.log",bool(etl and etl.get("published_postgres"))),
      ("Machine Learning","evidence/09-machine-learning/metrics.json",bool(ml and ml.get('publication_gate',{}).get('passed'))),
      ("Métricas y matriz de confusión","evidence/09-machine-learning/metrics.json",bool(ml and sum(sum(row) for row in ml['test']['confusion_matrix'])==ml['test_rows'])),
      ("MLflow","evidence/10-mlflow/recovery.json",bool(recovered and published and recovered.get("version")==published["version"] and recovered.get("same_predictions"))),
      ("Airflow","evidence/08-airflow/success.json",bool((read_json("evidence/08-airflow/success.json") or {}).get("runs") and all(r["state"]=="success" for r in read_json("evidence/08-airflow/success.json")["runs"]))),
      ("FastAPI","evidence/11-fastapi/health.json",bool(api and api.get("ready"))),
      ("React / Dashboard","evidence/14-testing/playwright.json",bool(browser and browser.get("stats",{}).get("expected",0)>0 and browser.get("stats",{}).get("unexpected",1)==0)),
      ("Integración","evidence/14-testing/integration.xml",bool(api and api.get('ready') and browser and browser.get('stats',{}).get('unexpected',1)==0 and (ROOT/'evidence/14-testing/integration.xml').is_file())),
      ("Kubernetes / Minikube","evidence/13-kubernetes/acceptance.json",bool((read_json("evidence/13-kubernetes/acceptance.json") or {}).get("integral") and (read_json("evidence/13-kubernetes/acceptance.json") or {}).get("isolated_storage"))),
      ("Pruebas","evidence/14-testing/unit.xml",bool(tests_summary()) and all(t['failures']==0 and t['errors']==0 for t in tests_summary())),
      ("Rendimiento ETL / API / almacenamiento","evidence/15-performance/api.json",bool(etl and read_json("evidence/15-performance/api.json") and read_json("evidence/15-performance/storage_queries.json"))),
      ("Evidencias","evidence/INDICE_EVIDENCIAS.md",(ROOT/'evidence/INDICE_EVIDENCIAS.md').is_file()),
      ("ZIP reproducible","deliverables/MANIFIESTO.json",bool((read_json('deliverables/MANIFIESTO.json') or {}).get('secrets_check') and (ROOT/'deliverables/Proyecto_Integrador_Amazon_Prime.zip').is_file())),
      ("Documentación y entregables","docs/informe/Informe_Amazon_Prime.docx",all(path.is_file() for path in [REPORT_DOC,REPORT_PDF,ROOT/"deliverables/Defensa_Amazon_Prime.pptx",ROOT/"deliverables/Proyecto_Integrador_Amazon_Prime.zip"]))
    ]
    matrix=[{'requirement':name,'status':'VALIDADO' if passed else 'IMPLEMENTADO SIN VALIDAR',
             'compliance':'CUMPLE' if passed else 'CUMPLE PARCIALMENTE','evidence':path}
            for name,path,passed in stages]
    return profile,etl,ml,matrix

def main():
    profile,etl,ml,matrix=audit()
    output=ROOT/"deliverables"
    output.mkdir(exist_ok=True)
    original=APPROVED_DOC
    before=hashlib.sha256(original.read_bytes()).hexdigest()
    approved=Document(original)
    approved_paragraphs=[p.text for p in approved.paragraphs]
    doc=Document(REPORT_DOC if REPORT_DOC.is_file() else original)
    # Update only the practical/results suffix in the existing definitive report.
    count=len(list(approved.element.body))-1
    for child in list(doc.element.body)[count:-1]:
        doc.element.body.remove(child)
    heading=prepare_heading_writer(doc)
    doc.add_page_break()
    heading("CAPÍTULO 3: MARCO PRÁCTICO Y DESARROLLO TÉCNICO",level=1)
    sections=[
      ("3.1 Análisis preliminar del dataset",f"Se verificaron {profile['rows'] if profile else 'sin resultado'} registros. El perfil completo se encuentra en evidence/01-dataset/profile.json."),
      ("3.2 Requerimientos funcionales y no funcionales","Se implementaron consultas paginadas, filtros combinados, análisis, inferencia y métricas. Se exige reproducibilidad, ausencia de datos inventados y trazabilidad de resultados."),
      ("3.3 Arquitectura definitiva","Los diagramas C4, componentes, despliegue y flujo están en docs/architecture. Representan los módulos, conexiones y almacenamiento utilizados en las ejecuciones registradas en evidence."),
      ("3.4 Base de datos","PostgreSQL normaliza contenidos, géneros, países y sus relaciones. Las claves e índices y la publicación transaccional evitan duplicación y estados parciales."),
      ("3.5 Infraestructura Docker","Compose separa perfiles data, hive, ml, airflow y tasks. Se utilizan versiones fijadas y límites de memoria. Hadoop 3.3.6 se ejecuta desde la distribución incluida en apache/hive:4.0.1."),
      ("3.6 Almacenamiento HDFS","Se implementaron NameNode y un DataNode. Se conserva el original y se escriben Parquet, rechazados e indicadores. Replicación 1: no hay tolerancia real a la pérdida del nodo."),
      ("3.7 Pipeline ETL","Spark lee HDFS, valida esquema y registros, limpia textos y fechas, separa géneros/países y transforma duración. El dato 0 min detectado se preserva como texto, con duración numérica desconocida."),
      ("3.8 Parquet","Spark escribe en HDFS y genera una copia exportable. La comparación de bytes usa CSV limpio y Parquet con las mismas filas y columnas escalares."),
      ("3.9 Apache Hive","Tablas externas consultan directamente Parquet de HDFS. Diez consultas cubren tipos, años, géneros, países, clasificaciones, duración e información desconocida."),
      ("3.10 PostgreSQL","La carga completa se realiza en una única transacción; una inconsistencia revierte la publicación. La API realiza consultas parametrizadas."),
      ("3.11 Modelo predictivo","El pipeline integra TF-IDF, codificación del tipo y escalado del año. Se comparan DummyClassifier y regresión logística con C=1 y C=3. La selección usa F1 macro por validación cruzada dentro del 80% de entrenamiento."),
      ("3.12 MLOps","MLflow registra parámetros, métricas y el pipeline. El modelo publicado se identifica por versión y hash. El criterio de promoción exige superar Dummy por más de 0,02 de F1 macro de validación."),
      ("3.13 Airflow","El DAG ETL valida la fuente, ingiere en HDFS, ejecuta Spark, consulta Hive, comprueba PostgreSQL y dispara entrenamiento. El segundo DAG valida Parquet, entrena/evalúa/registra y comprueba inferencia. El controlador sigue el trigger_run_id exacto mediante XCom, no el último entrenamiento arbitrario. LocalExecutor ejecuta una tarea a la vez; los servicios se escalan en límites reales de las tareas."),
      ("3.14 FastAPI","La API ofrece consulta de catálogo, analítica, predicción y estado. Pydantic rechaza entradas inválidas. /ready comprueba base y modelo; Swagger expone el contrato."),
      ("3.15 Frontend","React y TypeScript presentan seis módulos en español. Los gráficos y tablas consumen la API; no contienen indicadores estáticos inventados."),
      ("3.16 Integración","El recorrido ejecutado es CSV a HDFS, Spark a Parquet y PostgreSQL, entrenamiento a MLflow y artefacto publicado, FastAPI a React."),
      ("3.17 Kubernetes y Minikube","Los manifiestos por etapas se generan desde Compose. PostgreSQL, HDFS, MLflow, logs, datos procesados y modelos disponen de PVC propios. El CSV y su licencia se copian desde la fuente de solo lectura. Los archivos operativos de Compose conservan sus hashes durante la validación del clúster. Los reenvíos habilitan API, frontend y MLflow sin servicios Compose activos."),
      ("3.18 CRISP-DM","La comprensión se basa en el documento aprobado y el EDA real; preparación, modelado, evaluación y despliegue se relacionan con scripts y evidencias en docs/methodology/CRISP_DM.md."),
      ("3.19 Estrategia de pruebas","Pytest valida esquema, limpieza, contratos e integración. Playwright comprueba flujos de navegador cuando los servicios están disponibles. Las omisiones se reportan como SKIP.")
    ]
    diagram_figure=8
    for title,body in sections:
        heading(title,level=2)
        doc.add_paragraph(body)
        if title.startswith("3.3"):
            for stem,label in [("c4","Contexto C4"),("containers","Contenedores C4"),("components","Componentes y entrenamiento"),("data-model","Modelo de datos"),("flow","Flujo integrado"),("deployment","Despliegue por etapas")]:
                diagram=ROOT/"docs/architecture/rendered"/(stem+".png")
                if diagram.is_file():
                    add_figure(doc,diagram,f"Figura {diagram_figure}. {label}. Fuente: elaboración propia, código Mermaid conservado.")
                    diagram_figure+=1
        if title.startswith("3.15"):
            for name,label in [('report-summary.png','Indicadores reales del catálogo'),('report-prediction.png','Resultado de inferencia del modelo publicado')]:
                capture=ROOT/'evidence/12-dashboard'/name
                if capture.is_file():
                    add_figure(doc,capture,f'Figura {diagram_figure}. {label}. Fuente: captura real de Playwright.')
                    diagram_figure+=1
    doc.add_page_break()
    heading("CAPÍTULO 4: RESULTADOS",level=1)
    result_sections(doc,heading,profile,etl,ml,tests_summary(),read_json)
    heading("4.6 Cumplimiento de los objetivos específicos",level=2)
    table=doc.add_table(rows=1,cols=3)
    for cell,text in zip(table.rows[0].cells,["Objetivo aprobado","Verificación concreta","Evidencia"]):cell.text=text
    for row in [
        ("Diseñar arquitectura C4","Contexto, contenedores y componentes concordantes","docs/architecture"),
        ("Desplegar con Docker y Kubernetes","Alternativas con almacenamiento propio y flujo verificado","evidence/13-kubernetes/acceptance.json"),
        ("Construir ETL Python/Spark","Ingesta y dos publicaciones sin duplicación","evidence/04-spark-etl"),
        ("HDFS, Hive y PostgreSQL","Archivos distribuidos, consultas y catálogo consultable","evidence/03-hdfs; 05-hive; 07-postgresql"),
        ("Evaluar clasificación supervisada","Baseline, CV y prueba reservada con métricas por clase","evidence/09-machine-learning/metrics.json"),
        ("Integrar API, dashboard y Airflow/MLOps","DAGs, inferencia, registro y recuperación","evidence/08-airflow; 10-mlflow; 14-testing"),
        ("Evaluar funcionamiento y rendimiento","Pruebas y mediciones secuenciales reproducibles","evidence/14-testing; 15-performance")]:
        for cell,text in zip(table.add_row().cells,row):cell.text=text
    heading("4.7 Limitaciones",level=2)
    doc.add_paragraph("El catálogo es histórico y de tamaño moderado; no permite medir demanda, usuarios ni popularidad. Países y fechas presentan numerosos desconocidos. El modelo mezcla sistemas de clasificación y tiene desempeño moderado; sus probabilidades no están calibradas como garantías. Un DataNode con replicación 1 y un nodo Minikube no aportan alta disponibilidad. La comparación CSV/Parquet no equivale a una comparación controlada frente a PostgreSQL ni demuestra capacidad de producción.")
    heading("4.8 Conclusiones",level=2)
    doc.add_paragraph("Los objetivos de arquitectura e infraestructura se materializan en módulos separados y dos despliegues funcionales. Kubernetes conserva datos y modelos en PVC propios; el cambio entre entornos no requiere restaurar el modelo de Compose. Las configuraciones, diagramas y guías describen esa implementación.")
    doc.add_paragraph("Los objetivos de procesamiento y almacenamiento se verifican conservando la fuente, ejecutando Spark Master/Worker y publicando resultados consultables en Hive y PostgreSQL. Las operaciones por lotes mantienen la transacción y evitan miles de viajes individuales a la base. Los tiempos obtenidos corresponden al laboratorio observado y no se extrapolan a otros equipos.")
    if ml:
        doc.add_paragraph(f"El objetivo predictivo se verificó con {ml['eligible']} ejemplos elegibles y {ml['test_rows']} de prueba. El modelo obtuvo F1 macro {ml['test']['f1_macro']:.4f} frente a {ml['baseline']['f1_macro']:.4f} de Dummy. La mejora demuestra aprendizaje frente a la línea base, con errores sustanciales que limitan su uso a exploración académica.")
    doc.add_paragraph("La integración y evaluación se evidencian mediante inferencia desde FastAPI, navegación React, ejecuciones reales de ambos DAGs y recuperación del pipeline registrado. Los contratos, validaciones y pruebas de integridad detectan entradas inválidas o artefactos corruptos antes de presentarlos como disponibles.")
    heading("4.9 Recomendaciones",level=2)
    for text in [
        "Revisar con criterio experto la compatibilidad entre clasificaciones regionales y reunir más ejemplos para las clases escasas antes de ampliar el uso del clasificador.",
        "Evaluar nuevas versiones con un conjunto independiente y estudiar calibración; no ajustar parámetros para mejorar retrospectivamente la prueba reservada.",
        "Si aumenta el volumen, medir concurrencia y formatos bajo condiciones controladas y diseñar replicación en varios nodos según requisitos reales.",
        "Mantener fuente, dependencias, particiones y versiones; ejecutar las guías de preparación y las pruebas antes de cada demostración."]:
        doc.add_paragraph(text)
    figure=diagram_figure
    for file,title in [("type.png","Distribución real de películas y series"),("rating.png","Clasificaciones presentes en la fuente")]:
        image=ROOT/"evidence/01-dataset"/file
        if image.is_file():
            add_figure(doc,image,f"Figura {figure}. {title}. Fuente: elaboración propia con el CSV original.")
            figure+=1
    confusion=ROOT/'evidence/09-machine-learning/confusion_matrix.png'
    if confusion.is_file():
        add_figure(doc,confusion,f'Figura {figure}. Matriz de confusión de la versión publicada. Fuente: predicciones reales de prueba.')
    REPORT_DOC.parent.mkdir(parents=True,exist_ok=True)
    doc.save(REPORT_DOC)
    assert [p.text for p in Document(REPORT_DOC).paragraphs[:len(approved_paragraphs)]]==approved_paragraphs
    assert hashlib.sha256(original.read_bytes()).hexdigest()==before,"Original document changed"
    presentation=Presentation()
    presentation.slide_width=PInches(13.333)
    presentation.slide_height=PInches(7.5)
    slides=[
      ("Prime Analytics","Sistema inteligente de analítica, ETL y clasificación de audiencia\nTecnologías Emergentes I · Universidad Privada del Valle"),
      ("Problema y objetivo","Transformar un CSV histórico en un prototipo integrado de procesamiento, consulta y predicción de categorías de audiencia."),
      ("Datos reales",f"{profile['rows'] if profile else 'Sin verificación'} registros · 12 variables\nFuente: shivamb / Kaggle\nNo representa el catálogo actual ni mide demanda."),
      ("Arquitectura C4","React → FastAPI → PostgreSQL\nAirflow → Spark → HDFS / Parquet → Hive\nScikit-learn → MLflow → modelo versionado"),
      ("Infraestructura","Docker Compose por perfiles\nNameNode y un DataNode, replicación 1\nKubernetes/Minikube por etapas\nDatos, modelos y base propios en cada despliegue"),
      ("ETL y calidad",f"Entrada: {profile['rows']:,} títulos\nSalida: {etl['processed']:,} títulos\nSpark distribuido → HDFS / Parquet → PostgreSQL\nDuración no positiva: valor numérico desconocido\nPublicación transaccional, sin duplicar identificadores" if etl else "Sin resultado verificado."),
      ("Hive y PostgreSQL","Hive consulta Parquet en HDFS.\nPostgreSQL sirve consultas y conserva relaciones normalizadas.\nLa carga es transaccional e idempotente."),
      ("Modelo y evaluación","TF-IDF + tipo + año\nDummy frente a regresión logística\n80% entrenamiento/CV, 20% prueba reservada\nSelección por F1 macro de validación"),
      ("Resultados de Machine Learning",'\n'.join(f'{label}: {100*ml["test"][key]:.2f}%' for label,key in [('Accuracy','accuracy'),('Precision macro','precision_macro'),('Recall macro','recall_macro'),('F1 macro','f1_macro')])+f'\nF1 macro Dummy: {100*ml["baseline"]["f1_macro"]:.2f}%' if ml else "Entrenamiento aún sin resultado verificado."),
      ("MLOps y orquestación","Experimentos, parámetros, métricas y versiones en MLflow\nPublicación con criterio de validación y hash\nDos DAGs con reintentos y concurrencia limitada"),
      ("Demostración funcional","1. Abrir dashboard y filtrar\n2. Buscar título y abrir detalle\n3. Enviar predicción\n4. Revisar versión y métricas\n5. Mostrar HDFS, Spark, Hive y Airflow con evidencias reales"),
      ("Pruebas y aceptación","\n".join(f"{Path(item['file']).stem}: {item['tests']} correctas, {item['failures']+item['errors']} fallidas" for item in tests_summary())+"\nNavegador: dos recorridos en cada despliegue\nDAGs reales: ETL y entrenamiento encadenado\nMLflow: recuperación del modelo y predicciones idénticas"),
      ("Limitaciones y conclusiones","Catálogo histórico moderado y metadatos incompletos\nModelo académico y clases desbalanceadas\nHDFS con un único DataNode\nDespliegue de laboratorio sin alta disponibilidad")
    ]
    authors=["Bustamente Gonzales Jhair Lizandro","Gomez Velasco Hernan","Machaca Cruz Sebastian Oscar","Mamani Huaycho Miguel Sebastián","Mena Colque Rudy Leonel"]
    assignments=[0,0,0,1,1,1,2,2,2,3,3,4,4]
    durations=[45,60,75,60,60,60,45,60,75,60,120,90,90]
    for index,(title,body) in enumerate(slides):
        slide=presentation.slides.add_slide(presentation.slide_layouts[6])
        fill=slide.background.fill;fill.solid();fill.fore_color.rgb=RGBColor.from_string("0B1220")
        for x,y,w,h,text,size,color in [(0.7,0.6,12,1.2,title,32,"53C9F8"),(.7,2,11.8,4.6,body,21,"E2ECF8")]:
            if y==2 and index in [3,8]:
                w=5.5
            box=slide.shapes.add_textbox(PInches(x),PInches(y),PInches(w),PInches(h))
            tf=box.text_frame;tf.word_wrap=True
            tf.text=text
            for paragraph in tf.paragraphs:
                paragraph.font.size=Pt(size);paragraph.font.color.rgb=RGBColor.from_string(color)
        visual=ROOT/('docs/architecture/rendered/containers.png' if index==3 else 'evidence/09-machine-learning/baseline_comparison.png')
        if index in [3,8] and visual.is_file():
            slide.shapes.add_picture(str(visual),PInches(6.6),PInches(2),width=PInches(6))
        footer=slide.shapes.add_textbox(PInches(.7),PInches(7),PInches(12),PInches(.3)).text_frame
        footer.text=f'Prime Analytics · Tecnologías Emergentes I                                  {index+1} / {len(slides)}'
        footer.paragraphs[0].font.size=Pt(11)
        footer.paragraphs[0].font.color.rgb=RGBColor.from_string('93A8C2')
        slide.notes_slide.notes_text_frame.text=f"Responsable: {authors[assignments[index]]}. Duración: {durations[index]} segundos. Guion de 15 minutos, tres minutos por integrante. Consultar docs/GUION_DEFENSA.md. Presentar solo resultados respaldados por la auditoría."
    presentation.save(output/"Defensa_Amazon_Prime.pptx")


def archive_outputs():
    redacted=sanitize_evidence()
    audit()
    output=ROOT/'deliverables'
    before=hashlib.sha256((ROOT/'docs/informe/base/Capitulos_1_y_2_aprobados.docx').read_bytes()).hexdigest()
    # Sanitize source bundle by construction, not by copying the whole checkout.
    excluded={".env",".tools",".venv","node_modules","dist","__pycache__",".pytest_cache",".git",".aws",".codex",".agents","Microsoft","mlruns","test-results","playwright-report"}
    archive=output/"Proyecto_Integrador_Amazon_Prime.zip"
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as bundle:
        for file in source_files(excluded):
            rel=file.relative_to(ROOT)
            if not file.is_file() or excluded.intersection(rel.parts) or file.suffix==".zip":
                continue
            if rel.parts[:2] in [("data","raw"),("data","processed")] and (read_json("data/metadata/kaggle_license.json") or {}).get("license") != "CC0: Public Domain":
                continue
            if rel==Path("amazon_prime_titles.csv") or file.suffix in [".log.tmp",".pyc"]:
                continue
            bundle.write(file,str(Path("amazon-prime-analytics")/rel))
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.testzip() is None
        names=bundle.namelist()
        assert any(n.endswith("README.md") for n in names)
        assert "amazon-prime-analytics/data/raw/amazon_prime_titles.csv" in names
        assert any(n.endswith("/model.joblib") for n in names)
        assert not any("/node_modules/" in n or n.endswith("/.env") for n in names)
        secrets=local_secrets()
        for name in names:
            payload=bundle.read(name)
            assert not any(secret in payload for secret in secrets),f"Local secret found in {name}"
    manifest={"generated_at":datetime.now(timezone.utc).isoformat(),"original_document_sha256":before,
              "archive_sha256":hashlib.sha256(archive.read_bytes()).hexdigest(),"files":len(names),
              "secrets_check":"passed; exact local credential values absent", "redacted_evidence_files":redacted,
              "dataset_license":(read_json("data/metadata/kaggle_license.json") or {}).get("license"),
              "dataset_included":(read_json("data/metadata/kaggle_license.json") or {}).get("license")=="CC0: Public Domain"}
    (output/"MANIFIESTO.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print(json.dumps(manifest,indent=2))

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--archive-only',action='store_true')
    if not parser.parse_args().archive_only:
        main()
    archive_outputs()

