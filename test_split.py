import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import copy

doc = docx.Document('Telco_Churn_Threshold_Optimization_Academic_Report.docx')

# Paragraph indices that have justified multiline bullet points or numbered lists:
# We know from earlier audit:
target_indices = [
    158, 160, 180, 195, 197, 199, 207, 217, 219, 231, 237, 241, 265, 272, 274, 279, 281, 283
]

for idx in target_indices:
    p = doc.paragraphs[idx]
    lines = [l.strip() for l in p.text.split('\n') if l.strip()]
    if len(lines) <= 1:
        continue
    
    # Check if lines are bullets or numbered items
    p.text = lines[0]
    prev_elem = p._p
    
    # Get base run formatting
    base_rPr = None
    if p.runs and p.runs[0]._r.find(qn('w:rPr')) is not None:
        base_rPr = copy.deepcopy(p.runs[0]._r.find(qn('w:rPr')))
        
    for line in lines[1:]:
        new_p = copy.deepcopy(p._p)
        # remove existing runs
        for child in list(new_p):
            if child.tag.endswith('r'):
                new_p.remove(child)
        
        # create new run
        r = OxmlElement('w:r')
        if base_rPr is not None:
            r.append(copy.deepcopy(base_rPr))
        t = OxmlElement('w:t')
        t.text = line
        r.append(t)
        new_p.append(r)
        
        prev_elem.addnext(new_p)
        prev_elem = new_p

doc.save('Telco_Churn_Threshold_Optimization_Academic_Report_Split.docx')
print("Successfully split paragraphs.")

# Re-audit
doc2 = docx.Document('Telco_Churn_Threshold_Optimization_Academic_Report_Split.docx')
print(f"New paragraph count: {len(doc2.paragraphs)}")
