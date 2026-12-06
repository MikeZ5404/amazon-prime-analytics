from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from shared.settings import ROOT

PURPOSE={
 '01-dataset':'Perfil, nulos, duplicados, fuente y distribución observada',
 '02-docker':'Versiones, construcción y estado real de contenedores y volúmenes',
 '03-hdfs':'Ingesta, archivos, tamaños y DataNode de HDFS',
 '04-spark-etl':'Ejecución Spark distribuida, transformación y publicación real',
 '05-hive':'Sentencias SQL ejecutadas y filas devueltas por Hive',
 '07-postgresql':'Conteos, unicidad y persistencia de la publicación',
 '08-airflow':'Estados reales de DAGs, tareas, reintentos y logs',
 '09-machine-learning':'Validación cruzada, prueba reservada, clases y métricas',
 '10-mlflow':'Modelo registrado y recuperación comparada tras reinicio',
 '11-fastapi':'Respuesta real de API, contrato y disponibilidad',
 '12-dashboard':'Interfaz real y flujos interactivos sobre datos publicados',
 '13-kubernetes':'Jobs, pods, PVC, DAGs y aceptación del flujo por etapas',
 '14-testing':'Resultado de pruebas; revisar fallos, errores y omisiones',
 '15-performance':'Mediciones y muestras de ETL, API o consulta de formatos',
 '16-delivery':'Integridad del informe, presentación y paquete final'}

def main():
    lines=["# Índice de evidencias","","Los archivos son salidas reales, artefactos o capturas del proyecto. Los intentos fallidos permanecen identificados. Consultar README.md y evidence/16-delivery/verification.json para la verificación final.","",
           "| Código | Componente | Archivo / descripción | Fecha La Paz | Comando / fuente | Resultado demostrado | Informe |",
           "|---|---|---|---|---|---|---|"]
    for index,file in enumerate(sorted((ROOT/"evidence").rglob("*")),1):
        if not file.is_file() or file.name=="INDICE_EVIDENCIAS.md":
            continue
        relative=file.relative_to(ROOT)
        component=relative.parts[1]
        when=datetime.fromtimestamp(file.stat().st_mtime,tz=timezone.utc).astimezone(ZoneInfo("America/La_Paz")).isoformat()
        command="Script del componente"
        if file.suffix in [".log",".txt"]:
            head=file.read_text(encoding="utf-8",errors="replace")[:2000].splitlines()
            command=next((line.removeprefix("COMMAND ") for line in head if line.startswith("COMMAND ")),"Salida del servicio / tarea")
        if file.suffix==".png":
            command="Captura Playwright" if component=="12-dashboard" or 'browser' in file.name or 'dashboard' in relative.parts else "Gráfico de resultados o diagrama generado"
        for root_text in [str(ROOT).replace('\\','\\\\'),str(ROOT),ROOT.as_posix()]:
            command=command.replace(root_text,'<PROJECT_ROOT>')
        command=command.replace("|","/").replace("\n"," ")[:250]
        outcome=PURPOSE.get(component,"Salida verificable; consultar contenido y auditoría")
        if any(token in str(relative) for token in ['failure','attempt','diagnostic']):
            outcome="Fallo real / reintento; no equivale a prueba aprobada"
        lines.append(f"| EVI-{index:03d} | {component} | {relative.as_posix()} | {when} | {command} | {outcome} | Cap. 3 y 4 |")
    (ROOT/"evidence/INDICE_EVIDENCIAS.md").write_text("\n".join(lines),encoding="utf-8")

if __name__=="__main__":
    main()

