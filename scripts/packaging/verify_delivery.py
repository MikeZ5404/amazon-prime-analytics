"""Verify source preservation, current model, runtime proofs and deliverables."""
import hashlib
import json
import re
import zipfile
from datetime import datetime,timezone
from xml.etree import ElementTree as ET
from lxml import etree
from docx import Document
from pptx import Presentation
import pandas as pd
from shared.settings import ROOT
from shared.io import write_json
from scripts.packaging.secrets import local_secrets
from scripts.packaging.build_deliverables import audit


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT/path).read_text(encoding='utf-8-sig'))


def main():
    original=ROOT/'docs/informe/base/Capitulos_1_y_2_aprobados.docx'
    assert digest(original)=='0d5b7fe7cbbc40a490f4f761d867e1231071d558eda7b5c34d28e772b3f2b149'
    assert digest(ROOT/'data/raw/amazon_prime_titles.csv')=='ba54b448affd40f0813e470365b6860e647aead3a51e9196b93205eb0f031e8f'
    approved=Document(original)
    report=Document(ROOT/'docs/informe/Informe_Amazon_Prime.docx')
    children=list(approved.element.body)[:-1]
    assert all(etree.tostring(x,method='c14n')==etree.tostring(y,method='c14n') for x,y in zip(children,list(report.element.body)))
    with zipfile.ZipFile(original) as a,zipfile.ZipFile(ROOT/'docs/informe/Informe_Amazon_Prime.docx') as b:
        parser=etree.XMLParser(remove_blank_text=True)
        assert etree.tostring(etree.fromstring(a.read('word/styles.xml'),parser),method='c14n')==etree.tostring(etree.fromstring(b.read('word/styles.xml'),parser),method='c14n')
        assert all(a.read(name)==b.read(name) for name in a.namelist() if name.startswith('word/media/'))
    captions=[int(m[1]) for p in report.paragraphs if (m:=re.match(r'Figura (\d+)\.',p.text)) and int(m[1])>=8]
    assert captions==list(range(8,8+len(captions))),captions
    published=read('machine-learning/artifacts/published.json')
    folder=ROOT/'machine-learning/artifacts'/published['version']
    metrics=json.loads((folder/'metrics.json').read_text())
    assert digest(folder/'model.joblib')==published['model_sha256']
    assert digest(ROOT/'data/processed/catalog.parquet')==metrics['dataset_sha256']
    data=pd.read_parquet(ROOT/'data/processed/catalog.parquet')
    assert len(data)==9668 and data.show_id.is_unique
    assert len(pd.read_csv(ROOT/'data/processed/catalog.csv'))==len(data)
    cluster=read('evidence/13-kubernetes/acceptance.json')
    assert cluster['integral'] and cluster['isolated_storage']
    assert cluster['compose_files_before']==cluster['compose_files_after']
    split=read('evidence/09-machine-learning/split-verification.json')
    assert split['passed'] and split['version']==published['version']
    assert read('evidence/16-delivery/github-readiness.json')['passed']
    performance=read('evidence/15-performance/api.json')
    assert all(performance[name]['errors']==0 and performance[name]['requests']==30 for name in ['summary','contents','predict'])
    for path in ['evidence/14-testing/playwright.json','evidence/13-kubernetes/playwright.json']:
        stats=read(path)['stats']
        assert stats['expected']==2 and stats['unexpected']==0
    counts={}
    for name in ['unit','spark-unit','integration','vitest']:
        root=ET.parse(ROOT/'evidence/14-testing'/(name+'.xml')).getroot()
        suites=[root] if root.tag=='testsuite' else list(root)
        assert all(int(s.get('failures',0))==0 and int(s.get('errors',0))==0 and int(s.get('skipped',0))==0 for s in suites)
        counts[name]=sum(int(s.get('tests',0)) for s in suites)
    assert counts=={'unit':20,'spark-unit':3,'integration':4,'vitest':1},counts
    assert read('evidence/10-mlflow/recovery.json')['version']==published['version']
    assert read('evidence/10-mlflow/recovery.json')['same_predictions']
    matrix=audit()[3]
    assert all(row['compliance']=='CUMPLE' for row in matrix),matrix
    presentation=Presentation(ROOT/'deliverables/Defensa_Amazon_Prime.pptx')
    assert len(presentation.slides)==13
    for slide in presentation.slides:
        assert slide.has_notes_slide and 'Responsable:' in slide.notes_slide.notes_text_frame.text
        assert all(shape.left>=0 and shape.top>=0 and shape.left+shape.width<=presentation.slide_width+1000 and shape.top+shape.height<=presentation.slide_height+1000 for shape in slide.shapes)
    import fitz
    pdf=fitz.open(ROOT/'docs/informe/Informe_Amazon_Prime.pdf')
    text='\n'.join(page.get_text() for page in pdf)
    assert 'CAPÍTULO 3: MARCO PRÁCTICO Y DESARROLLO TÉCNICO' in text
    assert 'CAPÍTULO 4: RESULTADOS' in text
    assert 'CAPÍTULO 10:' not in text
    result={'checked_at':datetime.now(timezone.utc).isoformat(),'passed':True,
        'original_document_preserved':True,'approved_body_styles_media_preserved':True,
        'dataset_sha256':digest(ROOT/'data/raw/amazon_prime_titles.csv'),'catalog_rows':len(data),
        'published_version':published['version'],'unit_test_counts':counts,
        'browser_environments':['Compose','Kubernetes'],'kubernetes_integral':True,
        'pdf_pages':len(pdf),'slides':len(presentation.slides),'presentation_seconds':900,
        'figure_captions':captions,'requirements':len(matrix)}
    write_json(ROOT/'evidence/16-delivery/verification.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
