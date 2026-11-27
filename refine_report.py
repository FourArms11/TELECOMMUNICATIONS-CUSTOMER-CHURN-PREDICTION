import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
import re

# Open the original docx
doc = docx.Document('Telco_Churn_Threshold_Optimization_Academic_Report.docx')

print(f"Initial paragraphs: {len(doc.paragraphs)}")

# 1. Fix Acknowledgement (Plural form for two students)
for p in doc.paragraphs:
    if 'wish to express my profound gratitude' in p.text:
        text = p.text
        text = text.replace('I wish to express my profound gratitude', 'We wish to express our profound gratitude')
        text = text.replace('my project supervisor', 'our project supervisor')
        text = text.replace('his guidance, patient supervision', 'his continuous intellectual guidance, patient supervision')
        p.text = text
    elif 'I also extend my sincere gratitude' in p.text:
        text = p.text
        text = text.replace('I also extend my sincere gratitude', 'We also extend our sincere gratitude')
        p.text = text
    elif 'Furthermore, I acknowledge' in p.text:
        text = p.text
        text = text.replace('Furthermore, I acknowledge', 'Furthermore, we acknowledge')
        text = text.replace('Lastly, I am thankful to my family', 'Lastly, we are thankful to our families')
        text = text.replace('my family and peers', 'our families and peers')
        text = text.replace('for their constant moral encouragement and constructive discussions throughout the duration of my work',
                            'for their constant moral encouragement and constructive discussions throughout the duration of this work')
        p.text = text

# 2. Fix indicator function glyph 'ⅉ' in Chapter 1.2
for p in doc.paragraphs:
    if 'ⅉ' in p.text:
        p.text = p.text.replace('ⅉ(P ≥ τ)', '𝕀(P ≥ τ)')
        print(f"Fixed indicator glyph in paragraph: {p.text[:60]}")

# 3. Fix Elkan theoretical formula explanation in Chapter 6.5 and 2.2
for p in doc.paragraphs:
    if "Alignment with Elkan's Theoretical Bound" in p.text:
        old_text = p.text
        # Replace the flawed paragraph with mathematically rigorous explanation
        new_text = (
            "• Alignment with Elkan's Theoretical Bound & 5% Cost Plateau: According to Elkan's cost-sensitive "
            "decision theorem (2001), the theoretical Bayes-optimal threshold under asymmetric misclassification costs is: "
            "τ* = (C_FP − C_TN) / [(C_FP − C_TN) + (C_FN − C_TP)] = 45 / [45 + (500 − 100)] = 45 / 445 ≈ 0.1011. "
            "On the validation set, the business cost curve forms a broad, flat 5% cost plateau spanning across "
            "τ ∈ [0.04, 0.16]. While finite-sample variance on the single validation split identified an empirical minimum "
            "at τ = 0.06 ($69,035 test cost), the theoretical Bayes-optimal threshold (τ* = 0.101) achieves a virtually "
            "identical test cost ($68,615) while contacting 127 fewer non-churners (reducing marketing outreach from 70.0% "
            "to 61.0% of the customer base). A 30-seed stability analysis confirms that validation-selected thresholds "
            "have a mean of μ = 0.0997 ± 0.0324, demonstrating that empirical grid search cleanly converges to the "
            "theoretically optimal economic operating point."
        )
        p.text = new_text
        print("Updated Chapter 6.5 Elkan's bound explanation.")

# 4. Save intermediate progress
doc.save('Telco_Churn_Threshold_Optimization_Academic_Report_Refined.docx')
print("Saved intermediate docx.")
