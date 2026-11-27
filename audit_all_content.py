import docx
import re

doc = docx.Document('Telco_Churn_Threshold_Optimization_Academic_Report_Final.docx')
full_text = []
for i, p in enumerate(doc.paragraphs):
    if p.text.strip():
        full_text.append((i, p.text.strip()))

print(f"Total non-empty paragraphs: {len(full_text)}")

# Let's inspect specific chapters for accuracy
checks = [
    # Chapter 1 & 3: Dataset numbers
    r'7,?043', r'26\.54%?', r'5,?174', r'1,?869', r'2\.7[67]:1',
    # Missing values
    r'11\s+records?', r'1,?397\.47', r'tenure\s*=\s*0',
    # Chapter 4 & 5: Split sizes & model
    r'4,?225', r'1,?409', r'60/20/20', r'L-BFGS', r'C\s*=\s*1\.0',
    # Cost parameters
    r'\$500', r'\$100', r'\$45', r'\$0',
    # Evaluation metrics
    r'0\.8428', r'0\.8482', r'0\.6451', r'0\.6557',
    # Test results
    r'109,?595', r'69,?035', r'40,?560', r'37(?:\.0|\.01)?%',
    r'55\.08%?', r'97\.59%?',
    r'206', r'111', r'924', r'168',
    r'365', r'623', r'412', r'9'
]

found_checks = {}
for pattern in checks:
    matches = []
    for idx, txt in full_text:
        if re.search(pattern, txt):
            matches.append((idx, txt[:80]))
    found_checks[pattern] = len(matches)

print("\n--- Key Numeric & Methodological Mentions in Report ---")
for pattern, count in found_checks.items():
    print(f"Pattern {pattern:<25} -> {count} occurrences")
