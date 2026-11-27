import pypdf
import re

reader = pypdf.PdfReader('Telco_Churn_Threshold_Optimization_Academic_Report_Final.pdf')
print('Total pages in Final PDF:', len(reader.pages))

headings = [
    'CHAPTER 1: INTRODUCTION', '1.1 Background of the Project', '1.2 Problem Statement',
    '1.3 Motivation', '1.4 Project Objectives', '1.5 Scope and Assumptions', '1.6 Organization of the Report',
    'CHAPTER 2: LITERATURE REVIEW', '2.1 Introduction', '2.2 Review of Existing Research',
    '2.3 Comparison of Existing Approaches', '2.4 Limitations and Research Gap',
    'CHAPTER 3: DATASET DESCRIPTION', '3.1 Dataset Source and Description', '3.2 Dataset Characteristics',
    '3.3 Data Quality Assessment', '3.4 Exploratory Data Analysis', '3.5 Key Observations',
    'CHAPTER 4: PROPOSED METHODOLOGY', '4.1 Overview of the Proposed Approach', '4.2 Data Preprocessing',
    '4.3 Feature Engineering', '4.4 Proposed Model', '4.5 Training, Validation', '4.6 Evaluation Metrics',
    'CHAPTER 5: IMPLEMENTATION', '5.1 Hardware and Software', '5.2 Implementation Details',
    '5.3 Model Configuration', '5.4 Experimental Design',
    'CHAPTER 6: RESULTS AND DISCUSSION', '6.1 Experimental Results', '6.2 Model Performance Comparison',
    '6.3 Training and Validation', '6.4 Error Analysis', '6.5 Discussion',
    'CHAPTER 7: EXPLAINABILITY', '7.1 Interpretability Method', '7.2 Interpretation of Results', '7.3 Limitations of Explanations',
    'CHAPTER 8: CONCLUSION', '8.1 Conclusion', '8.2 Limitations', '8.3 Future Scope',
    'REFERENCES', 'APPENDIX', 'Appendix A:', 'Appendix B:', 'Appendix C:',
    'Figure 4.1', 'Figure 6.1', 'Figure 6.2', 'Figure 6.3',
    'Table 2.1', 'Table 3.1', 'Table 3.2', 'Table 4.1', 'Table 5.1', 'Table 5.2', 'Table 6.1', 'Table 6.2', 'Table 6.3', 'Table A.1'
]

# Track footer page number (e.g. "Page 1", "Page 2", "Page ii")
page_footer_nums = {}
for i, page in enumerate(reader.pages):
    txt = page.extract_text()
    # Find "Page X" at bottom
    m = re.search(r'Page\s+([ivx\d]+)', txt, re.IGNORECASE)
    if m:
        page_footer_nums[i + 1] = m.group(1)
    else:
        page_footer_nums[i + 1] = str(i + 1)

results = {}
for page_num, page in enumerate(reader.pages):
    # Skip TOC pages themselves (pages 6, 7, 8, 9, 10)
    if page_num + 1 in [6, 7, 8, 9, 10]:
        continue
    txt = page.extract_text()
    for h in headings:
        if h not in results and h.lower() in txt.lower():
            results[h] = (page_num + 1, page_footer_nums.get(page_num + 1, str(page_num + 1)))

print("\n--- EXACT PAGE MAPPING IN COMPILED PDF ---")
for h in headings:
    p_info = results.get(h, ("NOT FOUND", "NOT FOUND"))
    print(f"{h:<40} -> PDF Sheet {p_info[0]} (Document Page: {p_info[1]})")
