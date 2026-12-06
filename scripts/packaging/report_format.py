import copy
import re
import uuid
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def prepare_heading_writer(document):
    samples=list(document.paragraphs)
    reference1=next((p for p in samples if re.match(r"CAPÍTULO\s+1",p.text)),None)
    reference2=next((p for p in samples if p.text.startswith("1.1 ")),None)
    numbering=document.part.numbering_part.element
    abstract_ids=[int(n.get(qn("w:abstractNumId"))) for n in numbering.findall(qn("w:abstractNum"))]
    number_ids=[int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))]
    abstract_id=max(abstract_ids,default=0)+1
    number_id=max(number_ids,default=0)+1
    abstract=OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"),str(abstract_id))
    identity=OxmlElement('w:nsid');identity.set(qn('w:val'),uuid.uuid4().hex[:8].upper());abstract.append(identity)
    kind=OxmlElement('w:multiLevelType');kind.set(qn('w:val'),'multilevel');abstract.append(kind)
    for level,text,start in [(0,"CAPÍTULO %1:",3),(1,"%1.%2",1)]:
        item=OxmlElement("w:lvl");item.set(qn("w:ilvl"),str(level))
        for tag,value in [("start",str(start)),("numFmt","decimal"),("lvlText",text),("suff","space")]:
            node=OxmlElement("w:"+tag);node.set(qn("w:val"),value);item.append(node)
        abstract.append(item)
    first_number=numbering.find(qn('w:num'))
    if first_number is not None:
        first_number.addprevious(abstract)
    else:
        numbering.append(abstract)
    number=OxmlElement("w:num");number.set(qn("w:numId"),str(number_id))
    node=OxmlElement("w:abstractNumId");node.set(qn("w:val"),str(abstract_id));number.append(node)
    override=OxmlElement('w:lvlOverride');override.set(qn('w:ilvl'),'0')
    start=OxmlElement('w:startOverride');start.set(qn('w:val'),'3');override.append(start);number.append(override)
    numbering.append(number)
    def heading(text,level):
        clean=re.sub(r"^CAPÍTULO\s+\d+:\s*|^\d+\.\d+\s+","",text)
        paragraph=document.add_heading(clean,level=level)
        properties=paragraph._p.get_or_add_pPr()
        number_properties=OxmlElement("w:numPr")
        for tag,value in [("ilvl",str(level-1)),("numId",str(number_id))]:
            node=OxmlElement("w:"+tag);node.set(qn("w:val"),value);number_properties.append(node)
        properties.append(number_properties)
        reference=reference1 if level==1 else reference2
        if reference is not None:
            sample=next((r for r in reference.runs if r.text and r._r.rPr is not None),None)
            if sample is not None:
                for run in paragraph.runs:
                    if run._r.rPr is not None:
                        run._r.remove(run._r.rPr)
                    run._r.insert(0,copy.deepcopy(sample._r.rPr))
        return paragraph
    return heading

