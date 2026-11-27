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

# Paragraph P8: CERTIFICATE
# Paragraph P9: "This is to certify..."
# Paragraph P10: "To the best of my knowledge..."

# Format P9 & P10
p9 = doc.paragraphs[cert_idx + 1]
p9.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p9.paragraph_format.line_spacing = 1.5
p9.paragraph_format.space_before = Pt(0)
p9.paragraph_format.space_after = Pt(8)

p10 = doc.paragraphs[cert_idx + 2]
p10.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p10.paragraph_format.line_spacing = 1.5
p10.paragraph_format.space_before = Pt(0)
p10.paragraph_format.space_after = Pt(20) # Modest space after text (taking it upwards near content)

# P11: Date & Place (Left-aligned, near to the text content)
p11 = doc.paragraphs[cert_idx + 3]
p11.text = "Date: 25/11/26\nPlace: Patiala, Punjab"
p11.alignment = WD_ALIGN_PARAGRAPH.LEFT
p11.paragraph_format.line_spacing = 1.25
p11.paragraph_format.space_before = Pt(0)
p11.paragraph_format.space_after = Pt(45) # Generous space for physical signature

for r in p11.runs:
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

# P12: Signature line & Supervisor details directly on the downside (below Date & Place)
p12 = doc.paragraphs[cert_idx + 4]
p12.text = (
    "_____________________________________\n"
    "Signature of Project Supervisor\n"
    "Charchit Chandra\n"
    "Department of Computer Science and Engineering\n"
    "Thapar Institute of Engineering and Technology"
)
p12.alignment = WD_ALIGN_PARAGRAPH.LEFT
p12.paragraph_format.line_spacing = 1.25
p12.paragraph_format.space_before = Pt(0)
p12.paragraph_format.space_after = Pt(12)

for r in p12.runs:
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

# Clear any leftover placeholder paragraphs P13, P14, P15
for idx in [cert_idx + 5, cert_idx + 6, cert_idx + 7]:
    if idx < len(doc.paragraphs):
        p_extra = doc.paragraphs[idx]
        if "Declaration" not in p_extra.text and "DECLARATION" not in p_extra.text:
            p_extra.text = ""
            p_extra.paragraph_format.space_before = Pt(0)
            p_extra.paragraph_format.space_after = Pt(0)

# Save document
doc.save('Telco_Churn_Threshold_Optimization_Academic_Report_Final.docx')
print("Successfully updated Certificate page layout!")
