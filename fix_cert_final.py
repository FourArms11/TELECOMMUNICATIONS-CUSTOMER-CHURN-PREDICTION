"""Fix certificate page: replace supervisor signature block with template format."""
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from copy import deepcopy
import re

doc = Document('Telco_Churn_Threshold_Optimization_Academic_Report_Final.docx')

# Find the certificate section
cert_idx = None
for i, p in enumerate(doc.paragraphs):
    if p.text.strip() == 'CERTIFICATE':
        cert_idx = i
        break

print(f"CERTIFICATE found at P{cert_idx}")

# Print paragraphs around certificate for context
for i in range(cert_idx, min(cert_idx + 10, len(doc.paragraphs))):
    p = doc.paragraphs[i]
    txt = p.text.strip()
    runs_text = [r.text for r in p.runs]
    print(f"  P{i}: alignment={p.alignment}, text={repr(txt[:100])}")
    print(f"       runs={runs_text}")
    if p.paragraph_format.space_before:
        print(f"       space_before={p.paragraph_format.space_before}")
    if p.paragraph_format.space_after:
        print(f"       space_after={p.paragraph_format.space_after}")

# P11 is "Date: 25/11/26\nPlace: Patiala, Punjab"
# P12 is "_____________________________________\nSignature of Project Supervisor\nCharchit Chandra\nDepartment..."
# We need to change P12 to match template: "Signature of Project Evaluator / Supervisor: __________________________"
# And remove extra name/dept/university lines

p12 = doc.paragraphs[cert_idx + 4]  # Should be the signature block
print(f"\nTarget paragraph (cert_idx+4 = P{cert_idx+4}):")
print(f"  text = {repr(p12.text)}")

# Clear all runs in P12
for run in p12.runs:
    run.text = ""

# Check if it uses line breaks within the paragraph
# Need to clear the XML and rebuild
from lxml import etree
from docx.oxml.ns import qn

# Clear the paragraph content completely
for child in list(p12._element):
    tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
    if tag != 'pPr':  # Keep paragraph properties
        p12._element.remove(child)

# Add new run with the template text
new_run = p12.add_run("Signature of Project Evaluator / Supervisor: __________________________")
new_run.font.name = "Times New Roman"
new_run.font.size = Pt(12)

# Set alignment to left (matching template)
p12.alignment = WD_ALIGN_PARAGRAPH.LEFT

# Set reasonable spacing
p12.paragraph_format.space_before = Pt(24)
p12.paragraph_format.space_after = Pt(0)

# Also check if there are extra paragraphs after P12 that contain dept/university info
# that should be removed
for i in range(cert_idx + 5, min(cert_idx + 8, len(doc.paragraphs))):
    p = doc.paragraphs[i]
    txt = p.text.strip()
    print(f"\n  Checking P{i}: {repr(txt[:100])}")
    # If it's part of the old supervisor block (dept, university lines), clear it
    if txt and i < cert_idx + 7:
        if any(keyword in txt.lower() for keyword in ['department', 'thapar', 'charchit', 'engineering']):
            print(f"  -> Clearing old supervisor detail: {txt}")
            for run in p.runs:
                run.text = ""
            # Also clear any line-break content
            for child in list(p._element):
                tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
                if tag != 'pPr':
                    p._element.remove(child)

doc.save('Telco_Churn_Threshold_Optimization_Academic_Report_Final.docx')
print("\n✅ Certificate fixed and saved.")
