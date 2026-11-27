"""Ensure all major headings start at the top of a new page."""
from docx import Document
from docx.oxml.ns import qn
import re

doc = Document('Telco_Churn_Threshold_Optimization_Academic_Report_Final.docx')

# Major headings that should start on a new page (body content, not TOC entries)
# These are the actual body headings (after front matter), identified by index > ~130
# Also front-matter sections that need page breaks

fixed = []

for i, p in enumerate(doc.paragraphs):
    txt = p.text.strip()
    if not txt:
        continue
    
    runs = p.runs
    is_bold = runs and all(r.bold for r in runs if r.text.strip())
    
    # Skip TOC entries (they have tab + page number pattern and are in TOC range)
    if '\t' in txt and re.search(r'\d+$', txt):
        continue
    
    needs_break = False
    
    # Front-matter major sections (these should each start a new page)
    if txt in ['CERTIFICATE', 'DECLARATION', 'ACKNOWLEDGEMENT', 'ABSTRACT', 
                'TABLE OF CONTENTS', 'LIST OF ABBREVIATIONS']:
        needs_break = True
    
    # Body chapter headings (CHAPTER X: ...)
    if txt.startswith('CHAPTER') and is_bold and i > 100:
        needs_break = True
    
    # REFERENCES and APPENDIX in body
    if txt in ['REFERENCES', 'APPENDIX (OPTIONAL)'] and is_bold and i > 100:
        needs_break = True
    
    if needs_break:
        pf = p.paragraph_format
        if not pf.page_break_before:
            pf.page_break_before = True
            fixed.append(f"P{i}: {txt[:60]}")
            print(f"Added page_break_before to P{i}: {txt[:60]}")
        else:
            print(f"Already has page break - P{i}: {txt[:60]}")

print(f"\nFixed {len(fixed)} headings.")

# Also ensure LIST OF FIGURES and LIST OF TABLES headings start new pages
for i, p in enumerate(doc.paragraphs):
    txt = p.text.strip()
    if txt in ['LIST OF FIGURES', 'LIST OF TABLES'] and i > 90 and i < 130:
        pf = p.paragraph_format
        if not pf.page_break_before:
            pf.page_break_before = True
            print(f"Added page_break_before to P{i}: {txt}")

doc.save('Telco_Churn_Threshold_Optimization_Academic_Report_Final.docx')
print("\n✅ All major headings now start at top of new pages.")
