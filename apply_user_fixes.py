import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
import re

def apply_fixes(input_path, output_path):
    doc = docx.Document(input_path)
    print(f"Loaded {input_path}")

    # =========================================================================
    # 1. FIX SECOND PAGE (CERTIFICATE) SIGNATURE BLOCK & DATE
    # =========================================================================
    # Find certificate paragraphs
    cert_p_idx = None
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip() == "CERTIFICATE":
            cert_p_idx = i
            break
            
    print(f"Certificate heading found at P{cert_p_idx}")
    
    # In certificate, we want paragraphs:
    # Heading: CERTIFICATE
    # Body 1: "This is to certify..."
    # Body 2: "To the best of my knowledge..."
    # Then substantial vertical space (e.g. space_before=160pt or empty lines)
    # Then clean 2-column signature block at the bottom
    # Left: Date: 25/11/26 \n Place: Patiala, Punjab
    # Right: Signature of Project Supervisor: __________________________ \n Charchit Chandra \n Department of Computer Science and Engineering
    
    # Update date and signature paragraphs for Certificate
    for p in doc.paragraphs[cert_p_idx:cert_p_idx+10]:
        if "Signature of Project Supervisor" in p.text or "Place: Patiala" in p.text or "Date: ___" in p.text or "Date: 25/11/26" in p.text:
            p.text = "" # We will replace with clean structured paragraphs
            
    # Set spacing on paragraph P10 (Body 2 of Certificate)
    p10 = doc.paragraphs[cert_p_idx + 2] # "To the best of my knowledge..."
    p10.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    
    # Use paragraph cert_p_idx + 4 for the Date / Signature line with space_before=180pt to push it to the bottom
    sig_p1 = doc.paragraphs[cert_p_idx + 4]
    sig_p1.text = ""
    sig_p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
    sig_p1Pr = sig_p1._p.get_or_add_pPr()
    
    # Tab stop at 3.6 inches for supervisor signature
    tabs = OxmlElement('w:tabs')
    tab1 = OxmlElement('w:tab')
    tab1.set(qn('w:val'), 'left')
    tab1.set(qn('w:pos'), '5040') # 3.5 inches
    tabs.append(tab1)
    sig_p1Pr.append(tabs)
    
    spc = OxmlElement('w:spacing')
    spc.set(qn('w:before'), '3600') # ~180pt space to push directly to bottom
    spc.set(qn('w:after'), '80')
    spc.set(qn('w:line'), '280')
    sig_p1Pr.append(spc)
    
    r_date = sig_p1.add_run("Date: 25/11/26\tSignature of Project Supervisor: _____________________")
    r_date.font.name = 'Times New Roman'
    r_date.font.size = Pt(12)
    
    sig_p2 = doc.paragraphs[cert_p_idx + 5]
    sig_p2.text = ""
    sig_p2.alignment = WD_ALIGN_PARAGRAPH.LEFT
    sig_p2Pr = sig_p2._p.get_or_add_pPr()
    tabs2 = OxmlElement('w:tabs')
    tab2 = OxmlElement('w:tab')
    tab2.set(qn('w:val'), 'left')
    tab2.set(qn('w:pos'), '5040')
    tabs2.append(tab2)
    sig_p2Pr.append(tabs2)
    spc2 = OxmlElement('w:spacing')
    spc2.set(qn('w:before'), '60')
    spc2.set(qn('w:after'), '40')
    spc2.set(qn('w:line'), '280')
    sig_p2Pr.append(spc2)
    
    r_place = sig_p2.add_run("Place: Patiala, Punjab\tCharchit Chandra")
    r_place.font.name = 'Times New Roman'
    r_place.font.size = Pt(12)
    r_place.font.bold = False
    
    sig_p3 = doc.paragraphs[cert_p_idx + 6]
    sig_p3.text = ""
    sig_p3.alignment = WD_ALIGN_PARAGRAPH.LEFT
    sig_p3Pr = sig_p3._p.get_or_add_pPr()
    tabs3 = OxmlElement('w:tabs')
    tab3 = OxmlElement('w:tab')
    tab3.set(qn('w:val'), 'left')
    tab3.set(qn('w:pos'), '5040')
    tabs3.append(tab3)
    sig_p3Pr.append(tabs3)
    spc3 = OxmlElement('w:spacing')
    spc3.set(qn('w:before'), '20')
    spc3.set(qn('w:after'), '120')
    spc3.set(qn('w:line'), '280')
    sig_p3Pr.append(spc3)
    
    r_dept = sig_p3.add_run("\tDepartment of Computer Science and Engineering")
    r_dept.font.name = 'Times New Roman'
    r_dept.font.size = Pt(12)
    
    print("Fixed Certificate signature block and set Date: 25/11/26.")

    # =========================================================================
    # 2. ALSO SET DATE ON DECLARATION (PAGE iii)
    # =========================================================================
    for i, p in enumerate(doc.paragraphs[15:35]):
        if "Date:" in p.text and ("_____" in p.text or "Date:" == p.text.strip()):
            p.text = "Date: 25/11/26"
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            for r in p.runs:
                r.font.name = 'Times New Roman'
                r.font.size = Pt(12)
            print(f"Updated Declaration Date at P{15+i} to 25/11/26.")

    # =========================================================================
    # 3. MOVE LIST OF FIGURES INTO TABLE OF CONTENTS (ELIMINATING EMPTY PAGE)
    # =========================================================================
    # Find P96 (the page break before LIST OF FIGURES)
    lof_idx = None
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip() == "LIST OF FIGURES":
            lof_idx = i
            break
            
    print(f"LIST OF FIGURES found at P{lof_idx}")
    
    # Paragraph preceding LIST OF FIGURES
    pre_lof = doc.paragraphs[lof_idx - 1]
    # Remove any page break <w:br w:type="page"/> from pre_lof
    for r in pre_lof._p.findall(qn('w:r')):
        for br in r.findall(qn('w:br')):
            if br.get(qn('w:type')) == 'page':
                r.remove(br)
                print("Removed page break before LIST OF FIGURES.")
                
    # Also ensure pre_lof text is empty or clean
    pre_lof.text = ""
    
    # Set spacing before LIST OF FIGURES heading
    p_lof = doc.paragraphs[lof_idx]
    p_lof_Pr = p_lof._p.get_or_add_pPr()
    spc_lof = OxmlElement('w:spacing')
    spc_lof.set(qn('w:before'), '360') # 18pt space before to clearly separate from TOC
    spc_lof.set(qn('w:after'), '140')
    p_lof_Pr.append(spc_lof)
    
    # Now in Table of Contents entries:
    # Update page numbers for:
    # "List of Figures" -> vii (since it now sits right under Table of Contents on page vii!)
    # "List of Tables" -> viii
    # "List of Abbreviations" -> ix
    for p in doc.paragraphs[35:100]:
        if "List of Figures\t" in p.text:
            p.text = p.text.replace("List of Figures\tviii", "List of Figures\tvii")
            print("Updated TOC entry: List of Figures -> vii")
        elif "List of Tables\t" in p.text:
            p.text = p.text.replace("List of Tables\tix", "List of Tables\tviii")
            print("Updated TOC entry: List of Tables -> viii")
        elif "List of Abbreviations\t" in p.text:
            p.text = p.text.replace("List of Abbreviations\tx", "List of Abbreviations\tix")
            print("Updated TOC entry: List of Abbreviations -> ix")

    # =========================================================================
    # 4. PREVENT ORPHAN HEADINGS: KEEP HEADINGS WITH CONTENT (keep_with_next)
    # =========================================================================
    # Every chapter title, section heading (1.1, 1.2...), table caption,
    # figure caption, and code listing caption MUST have keep_with_next = True
    keep_count = 0
    for i, p in enumerate(doc.paragraphs):
        txt = p.text.strip()
        is_heading_or_caption = (
            re.match(r'^(CHAPTER\s+\d+|[1-8]\.\d+|Table\s+\d+\.\d+|Figure\s+\d+\.\d+|Listing\s+C\.\d+|Appendix\s+[A-C]:|REFERENCES|APPENDIX)', txt, re.IGNORECASE)
            or (txt.isupper() and len(txt) < 60 and not txt.startswith('•'))
            or p.style.name.startswith('Heading')
            or ('Figure 4.1' in txt or 'Figure 6.1' in txt or 'Figure 6.2' in txt or 'Figure 6.3' in txt)
            or ('Table 2.1' in txt or 'Table 3.1' in txt or 'Table 3.2' in txt or 'Table 4.1' in txt or 'Table 5.1' in txt or 'Table 5.2' in txt or 'Table 6.1' in txt or 'Table 6.2' in txt or 'Table 6.3' in txt or 'Table A.1' in txt)
        )
        
        # Also, introductory sentences before figures like "Figure 6.1 displays the trade-off..."
        if "displays the trade-off curves" in txt or "illustrates the Receiver Operating" in txt or "visually compares the confusion matrices" in txt:
            is_heading_or_caption = True
            
        if is_heading_or_caption and i >= 135: # In document body
            p.paragraph_format.keep_with_next = True
            # Also ensure keep_together (no page break inside the heading paragraph)
            p.paragraph_format.keep_together = True
            keep_count += 1

    print(f"Enforced keep_with_next and keep_together on {keep_count} body headings and captions.")

    # =========================================================================
    # 5. PREVENT ROWS BREAKING ACROSS PAGES (cantSplit on table rows)
    # =========================================================================
    table_rows_count = 0
    for t in doc.tables:
        for r_idx, row in enumerate(t.rows):
            trPr = row._tr.get_or_add_trPr()
            # Add cantSplit
            cantSplit = OxmlElement('w:cantSplit')
            trPr.append(cantSplit)
            
            # Repeat header on subsequent pages if table breaks
            if r_idx == 0:
                tblHeader = OxmlElement('w:tblHeader')
                trPr.append(tblHeader)
            table_rows_count += 1
            
    print(f"Applied cantSplit and tblHeader across {table_rows_count} table rows in {len(doc.tables)} tables.")

    doc.save(output_path)
    print(f"Saved refined document to: {output_path}")

apply_fixes(
    'Telco_Churn_Threshold_Optimization_Academic_Report_Final.docx',
    'Telco_Churn_Threshold_Optimization_Academic_Report_Final.docx'
)
