import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

doc = docx.Document('Telco_Churn_Threshold_Optimization_Academic_Report_Final.docx')

# Define the exact TOC entries and their target page numbers
toc_entries = [
    ("Certificate", "ii", True, 0),
    ("Declaration", "iii", True, 0),
    ("Acknowledgement", "iv", True, 0),
    ("Abstract", "v", True, 0),
    ("Keywords", "v", True, 0),
    ("Table of Contents", "vi", True, 0),
    ("List of Figures", "viii", True, 0),
    ("List of Tables", "ix", True, 0),
    ("List of Abbreviations", "x", True, 0),
    ("CHAPTER 1: INTRODUCTION", "1", True, 0),
    ("1.1 Background of the Project", "1", False, 1),
    ("1.2 Problem Statement", "2", False, 1),
    ("1.3 Motivation", "3", False, 1),
    ("1.4 Project Objectives", "4", False, 1),
    ("1.5 Scope and Assumptions", "4", False, 1),
    ("1.6 Organization of the Report", "4", False, 1),
    ("CHAPTER 2: LITERATURE REVIEW", "5", True, 0),
    ("2.1 Introduction", "5", False, 1),
    ("2.2 Review of Existing Research", "5", False, 1),
    ("2.3 Comparison of Existing Approaches", "7", False, 1),
    ("2.4 Limitations and Research Gap", "8", False, 1),
    ("CHAPTER 3: DATASET DESCRIPTION AND EXPLORATORY DATA ANALYSIS", "9", True, 0),
    ("3.1 Dataset Source and Description", "9", False, 1),
    ("3.2 Dataset Characteristics", "9", False, 1),
    ("3.3 Data Quality Assessment", "11", False, 1),
    ("3.4 Exploratory Data Analysis", "12", False, 1),
    ("3.5 Key Observations", "13", False, 1),
    ("CHAPTER 4: PROPOSED METHODOLOGY", "14", True, 0),
    ("4.1 Overview of the Proposed Approach", "14", False, 1),
    ("4.2 Data Preprocessing", "15", False, 1),
    ("4.3 Feature Engineering / Feature Extraction", "15", False, 1),
    ("4.4 Proposed Model / Algorithm", "16", False, 1),
    ("4.5 Training, Validation, and Test Strategy", "16", False, 1),
    ("4.6 Evaluation Metrics", "17", False, 1),
    ("CHAPTER 5: IMPLEMENTATION AND EXPERIMENTAL SETUP", "18", True, 0),
    ("5.1 Hardware and Software Requirements", "18", False, 1),
    ("5.2 Implementation Details", "19", False, 1),
    ("5.3 Model Configuration and Hyperparameters", "20", False, 1),
    ("5.4 Experimental Design", "20", False, 1),
    ("CHAPTER 6: RESULTS AND DISCUSSION", "21", True, 0),
    ("6.1 Experimental Results", "21", False, 1),
    ("6.2 Model Performance Comparison", "22", False, 1),
    ("6.3 Training and Validation Analysis", "24", False, 1),
    ("6.4 Error Analysis", "25", False, 1),
    ("6.5 Discussion", "25", False, 1),
    ("CHAPTER 7: EXPLAINABILITY AND MODEL INTERPRETATION", "27", True, 0),
    ("7.1 Interpretability Method", "27", False, 1),
    ("7.2 Interpretation of Results", "27", False, 1),
    ("7.3 Limitations of Explanations", "28", False, 1),
    ("CHAPTER 8: CONCLUSION AND FUTURE SCOPE", "29", True, 0),
    ("8.1 Conclusion", "29", False, 1),
    ("8.2 Limitations", "30", False, 1),
    ("8.3 Future Scope", "30", False, 1),
    ("REFERENCES", "31", True, 0),
    ("APPENDIX (OPTIONAL)", "32", True, 0),
    ("Appendix A: Additional Results", "32", False, 1),
    ("Appendix B: Reproducibility Information", "33", False, 1),
    ("Appendix C: Selected Code Snippets", "33", False, 1),
]

figures_entries = [
    ("Figure 4.1: Architectural Flowchart of Decision Threshold Optimization Pipeline", "14"),
    ("Figure 6.1: Trade-Off Curves: Metrics and Business Cost vs. Threshold (Validation Set)", "23"),
    ("Figure 6.2: Receiver Operating Characteristic (ROC) and Precision-Recall Curves (Test Set)", "24"),
    ("Figure 6.3: Confusion Matrix Comparison: Default (0.50) vs. Business-Optimal (0.06)", "26")
]

tables_entries = [
    ("Table 2.1: Comparison of Existing Approaches in Churn Prediction and Threshold Optimization", "7"),
    ("Table 3.1: Detailed Attribute Description and Feature Taxonomy of IBM Telco Churn Dataset", "10"),
    ("Table 3.2: Class Label Distribution and Imbalance Ratio in Raw Dataset", "11"),
    ("Table 4.1: Asymmetric Financial Business Cost Matrix for Customer Churn Interventions", "17"),
    ("Table 5.1: Computing Environment, Hardware Specifications, and Software Dependencies", "18"),
    ("Table 5.2: Hyperparameter Configuration for Scikit-Learn Logistic Regression Pipeline", "20"),
    ("Table 6.1: Validation Set Metric Trajectories across Representative Decision Thresholds", "21"),
    ("Table 6.2: Comprehensive Test Set Performance Comparison across Decision Strategies", "22"),
    ("Table 6.3: Detailed Confusion Matrix Counts and Disaggregated Cost Breakdown on Test Set", "25"),
    ("Table A.1: Comprehensive Test Partition Performance Metrics and Raw Confusion Matrix Counts", "32")
]

def format_toc_paragraph(p, title, page_str, is_bold=False, indent_level=0):
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    
    # Configure pPr
    pPr = p._p.get_or_add_pPr()
    
    # Remove existing tabs and spacing
    for child in list(pPr):
        if child.tag.endswith('tabs') or child.tag.endswith('spacing') or child.tag.endswith('ind'):
            pPr.remove(child)
            
    # Add tab stop at 6.5 inches (9360 dxa) with dot leader
    tabs = OxmlElement('w:tabs')
    tab = OxmlElement('w:tab')
    tab.set(qn('w:val'), 'right')
    tab.set(qn('w:leader'), 'dot')
    tab.set(qn('w:pos'), '9360')
    tabs.append(tab)
    pPr.append(tabs)
    
    # Spacing
    spacing = OxmlElement('w:spacing')
    spacing.set(qn('w:before'), '20')
    spacing.set(qn('w:after'), '30')
    spacing.set(qn('w:line'), '260')
    spacing.set(qn('w:lineRule'), 'auto')
    pPr.append(spacing)
    
    if indent_level > 0:
        ind = OxmlElement('w:ind')
        ind.set(qn('w:left'), str(indent_level * 360))
        pPr.append(ind)
        
    # Run 1: Title
    r1 = p.add_run(title)
    r1.font.name = 'Times New Roman'
    r1.font.size = Pt(11)
    r1.font.bold = is_bold
    
    # Run 2: Tab character
    r2 = p.add_run("\t")
    r2.font.name = 'Times New Roman'
    r2.font.size = Pt(11)
    
    # Run 3: Page number
    r3 = p.add_run(page_str)
    r3.font.name = 'Times New Roman'
    r3.font.size = Pt(11)
    r3.font.bold = is_bold

# Find start of TOC, List of Figures, List of Tables in doc.paragraphs
toc_start_idx = None
lof_start_idx = None
lot_start_idx = None

for i, p in enumerate(doc.paragraphs):
    txt = p.text.strip()
    if txt == "TABLE OF CONTENTS":
        toc_start_idx = i
    elif txt == "LIST OF FIGURES":
        lof_start_idx = i
    elif txt == "LIST OF TABLES":
        lot_start_idx = i

print(f"Indices: TOC={toc_start_idx}, LOF={lof_start_idx}, LOT={lot_start_idx}")

# Update TOC paragraphs
# In original doc, TOC entries are from toc_start_idx + 1 up to lof_start_idx - 1
current_p_idx = toc_start_idx + 1
for title, page_str, is_bold, indent in toc_entries:
    p = doc.paragraphs[current_p_idx]
    format_toc_paragraph(p, title, page_str, is_bold, indent)
    current_p_idx += 1

print(f"Updated {len(toc_entries)} TOC entries up to paragraph {current_p_idx - 1}.")

# Update LOF entries
current_lof_idx = lof_start_idx + 1
for title, page_str in figures_entries:
    p = doc.paragraphs[current_lof_idx]
    format_toc_paragraph(p, title, page_str, False, 0)
    current_lof_idx += 1

print(f"Updated {len(figures_entries)} LOF entries.")

# Update LOT entries
current_lot_idx = lot_start_idx + 1
for title, page_str in tables_entries:
    p = doc.paragraphs[current_lot_idx]
    format_toc_paragraph(p, title, page_str, False, 0)
    current_lot_idx += 1

print(f"Updated {len(tables_entries)} LOT entries.")

doc.save('Telco_Churn_Threshold_Optimization_Academic_Report_Final.docx')
print("Successfully saved updated Word Document with pristine Table of Contents!")
