import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

doc = docx.Document('Telco_Churn_Threshold_Optimization_Academic_Report_Final.docx')

# Find Certificate heading
cert_idx = None
for i, p in enumerate(doc.paragraphs):
    if p.text.strip() == "CERTIFICATE":
        cert_idx = i
        break

print(f"Certificate found at P{cert_idx}")

# P9: Body 1
p9 = doc.paragraphs[cert_idx + 1]
p9.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p9.paragraph_format.line_spacing = 1.5
p9.paragraph_format.space_before = Pt(0)
p9.paragraph_format.space_after = Pt(8)

# P10: Body 2
p10 = doc.paragraphs[cert_idx + 2]
p10.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p10.paragraph_format.line_spacing = 1.5
p10.paragraph_format.space_before = Pt(0)
p10.paragraph_format.space_after = Pt(28) # Clean, natural spacing near text content

# P11: Date & Place
p11 = doc.paragraphs[cert_idx + 3]
p11.text = "Date: 25/11/26\nPlace: Patiala, Punjab"
p11.alignment = WD_ALIGN_PARAGRAPH.LEFT
p11.paragraph_format.line_spacing = 1.3
p11.paragraph_format.space_before = Pt(0)
p11.paragraph_format.space_after = Pt(28) # Space before signature line

for r in p11.runs:
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

# P12: Supervisor signature line exactly as in template:
# "Signature of Project Evaluator / Supervisor: __________________________"
p12 = doc.paragraphs[cert_idx + 4]
p12.text = "Signature of Project Evaluator / Supervisor: __________________________"
p12.alignment = WD_ALIGN_PARAGRAPH.LEFT
p12.paragraph_format.line_spacing = 1.5
p12.paragraph_format.space_before = Pt(0)
p12.paragraph_format.space_after = Pt(12)

for r in p12.runs:
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

# Clear any trailing unused paragraphs before Declaration
for idx in range(cert_idx + 5, cert_idx + 10):
    if idx < len(doc.paragraphs):
        p_extra = doc.paragraphs[idx]
        if "DECLARATION" in p_extra.text or "We hereby declare" in p_extra.text:
            break
        p_extra.text = ""
        p_extra.paragraph_format.space_before = Pt(0)
        p_extra.paragraph_format.space_after = Pt(0)

doc.save('Telco_Churn_Threshold_Optimization_Academic_Report_Final.docx')
print("Applied exact template supervisor signature line.")
