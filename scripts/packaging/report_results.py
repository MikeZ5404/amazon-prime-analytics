"""Human-readable result tables derived only from persisted measurements."""
from pathlib import Path
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def table(doc,headers,rows):
    result=doc.add_table(rows=1,cols=len(headers))
    borders=OxmlElement('w:tblBorders')
    for edge in ['top','left','bottom','right','insideH','insideV']:
        line=OxmlElement('w:'+edge)
        for key,value in [('val','single'),('sz','4'),('color','B7C9D6')]:
            line.set(qn('w:'+key),value)
        borders.append(line)
    result._tbl.tblPr.append(borders)
    for cell,value in zip(result.rows[0].cells,headers):
        cell.text=str(value)
    for row in rows:
        for cell,value in zip(result.add_row().cells,row):
            cell.text=str(value)


def result_sections(doc,heading,profile,etl,ml,tests,read):
    heading('4.1 Procesamiento ETL',level=2)
    if etl:
        table(doc,['Indicador','Resultado'],[
            ('Entrada / procesados / rechazados',f"{etl['input']} / {etl['processed']} / {etl['rejected']}"),
            ('Modo',etl['mode']),('Tiempo total',f"{etl['total_seconds']:.3f} s"),
            ('Rendimiento',f"{etl['rows_per_second']:.2f} filas/s"),
            ('CSV / Parquet equivalentes',f"{etl['csv_bytes']} / {etl['parquet_bytes']} bytes"),
            ('Reducción de almacenamiento',f"{100*(1-etl['parquet_bytes']/etl['csv_bytes']):.2f}%"),
            ('Publicación PostgreSQL',etl['published_postgres'])])
        doc.add_paragraph('Los tiempos corresponden a una ejecución local concreta, con un worker y memoria limitada. El tiempo de carga incluye la exportación y la publicación; las mediciones parciales no representan etapas disjuntas y no deben sumarse como un presupuesto independiente.')
    heading('4.2 Calidad de datos',level=2)
    if profile:
        table(doc,['Variable','Nulos en la fuente'],profile['nulls'].items())
        doc.add_paragraph(f"Fuente: {profile['rows']} registros, {profile['duplicate_ids']} identificadores duplicados y {profile['duplicate_rows']} filas duplicadas. Los campos desconocidos permanecen como NULL; no se inventan países, directores, fechas ni etiquetas. El catálogo conserva registros sin clasificación, pero el aprendizaje supervisado los excluye.")
    heading('4.3 Modelo predictivo',level=2)
    if ml:
        doc.add_paragraph(f"Versión publicada: {ml['version']}. Algoritmo seleccionado: {ml['algorithm']}. Se utilizaron {ml['eligible']} ejemplos elegibles: {ml['train_rows']} para entrenamiento y validación, y {ml['test_rows']} para prueba reservada. Se eliminaron coincidencias de identidad y descripciones normalizadas antes de la partición; se excluyeron clases con menos de 15 ejemplos.")
        table(doc,['Métrica en prueba','Dummy','Modelo seleccionado'],[
            (name,f"{ml['baseline'][key]:.4f}",f"{ml['test'][key]:.4f}") for name,key in [
                ('Accuracy','accuracy'),('Precision macro','precision_macro'),('Recall macro','recall_macro'),
                ('F1 macro','f1_macro'),('F1 ponderado','f1_weighted')]])
        table(doc,['Candidato','F1 macro de validación cruzada'],[(name,f'{value:.4f}') for name,value in ml['validation_f1_macro'].items()])
        doc.add_paragraph('La selección usa exclusivamente validación cruzada de tres particiones dentro del entrenamiento. El conjunto de prueba se reserva para evaluación final; no se utiliza para seleccionar C. El modelo supera el clasificador mayoritario, pero su F1 macro muestra confusiones sustanciales entre sistemas de clasificación y clases escasas. No sustituye una clasificación oficial ni se usa para decidir acceso de menores.')
        table(doc,['Clase','Precision','Recall','F1','Soporte'],[
            (label,f"{ml['test']['classification_report'][label]['precision']:.3f}",
             f"{ml['test']['classification_report'][label]['recall']:.3f}",
             f"{ml['test']['classification_report'][label]['f1-score']:.3f}",
             int(ml['test']['classification_report'][label]['support'])) for label in ml['labels']])
        doc.add_paragraph('La matriz de confusión completa se conserva en metrics.json y se visualiza con sus etiquetas en el módulo Modelo. MLflow conserva el pipeline completo; la recuperación verificada después de reiniciar se registra en evidence/10-mlflow/recovery.json.')
    heading('4.4 Pruebas, consultas e integración',level=2)
    table(doc,['Resultado JUnit','Pruebas','Fallos / errores','Omitidas'],[
        (Path(t['file']).name,t['tests'],f"{t['failures']} / {t['errors']}",t['skipped']) for t in tests])
    doc.add_paragraph('Cada suite conserva su resultado JUnit. Las evidencias de fallos iniciales se mantienen como diagnóstico y no se presentan como éxitos.')
    for label,path in [('Compose','evidence/14-testing/playwright.json'),('Kubernetes','evidence/13-kubernetes/playwright.json')]:
        browser=read(path)
        if browser:
            stats=browser['stats']
            doc.add_paragraph(f"Navegador en {label}: {stats['expected']} pruebas correctas, {stats['unexpected']} fallidas y {stats['skipped']} omitidas. Se verifican navegación, búsqueda, filtros, detalle, inferencia, analítica, procesamiento y respuesta ante una interrupción de red inducida por la prueba.")
    hive=read('evidence/05-hive/results.json')
    if hive:
        doc.add_paragraph(f"Hive ejecutó {len(hive['queries'])} sentencias, incluyendo preparación y diez consultas analíticas, en {hive['seconds']:.3f} s. Los resultados íntegros están en evidence/05-hive/results.json.")
        table(doc,['Consulta analítica','Filas de resultado','Segundos'],[
            (' '.join(q['sql'].split())[:110],len(q['rows']),f"{q['seconds']:.3f}") for q in hive['queries'] if q['sql'].lstrip().upper().startswith(('SELECT','WITH'))])
    kubernetes=read('evidence/13-kubernetes/acceptance.json')
    airflow=read('evidence/08-airflow/success.json')
    if airflow:
        doc.add_paragraph(f"Compose: {len(airflow['runs'])} ejecuciones verificadas de los DAGs, incluyendo el entrenamiento disparado por ETL. Cada estado y log de tarea se conserva en evidence/08-airflow.")
    if kubernetes:
        doc.add_paragraph('Kubernetes: '+('flujo integral verificado por etapas.' if kubernetes.get('integral') else 'validación integral todavía pendiente.')+' El escalado secuencial permite usar el clúster de 4 GiB; no demuestra operación simultánea ni alta disponibilidad. Ver evidence/13-kubernetes/acceptance.json.')
    heading('4.5 Rendimiento y alcance experimental',level=2)
    api=read('evidence/15-performance/api.json')
    if api:
        table(doc,['Operación','Peticiones','Media ms','P95 ms','Errores'],[
            (name,value['requests'],f"{value['mean_ms']:.2f}",f"{value['p95_ms']:.2f}",value['errors'])
            for name,value in api.items() if isinstance(value,dict) and 'requests' in value])
        doc.add_paragraph('Peticiones secuenciales sobre loopback IPv4, sin prueba de carga concurrente. P95 por rango más próximo. Se conserva cada latencia, condición y error en el JSON; estos valores no permiten extrapolar capacidad de producción.')
    storage=read('evidence/15-performance/storage_queries.json')
    if storage:
        table(doc,['Formato','Media s','Mediana s','Repeticiones'],[
            (name,f"{storage[name]['mean']:.4f}",f"{storage[name]['median']:.4f}",len(storage[name]['seconds'])) for name in ['csv','parquet']])
        doc.add_paragraph('La consulta agrupa los mismos registros por tipo. Se vacía la caché de Spark entre iteraciones; la caché del sistema operativo permanece sin controlar. Es una comparación exploratoria en un catálogo pequeño, no una garantía general de aceleración.')
