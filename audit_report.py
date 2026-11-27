import docx
import re

doc = docx.Document('Telco_Churn_Threshold_Optimization_Academic_Report.docx')

print(f"Total Paragraphs: {len(doc.paragraphs)}")
print(f"Total Tables: {len(doc.tables)}")

# 1. Check for soft-breaks (<w:br/>) in justified paragraphs
soft_breaks = []
for i, p in enumerate(doc.paragraphs):
    xml = p._p.xml
    if 'w:val="both"' in xml and '<w:br' in xml:
        soft_breaks.append((i, p.text[:80].replace('\n', ' ')))

print(f"\n1. Justified paragraphs containing soft line breaks (<w:br/>): {len(soft_breaks)}")
for idx, txt in soft_breaks:
    print(f"   P{idx}: {txt}")

# 2. Check for corrupted glyphs or strange characters
corrupt_chars = ['ⅉ', '', '□', '■', '']
found_corrupt = []
for i, p in enumerate(doc.paragraphs):
    for c in corrupt_chars:
        if c in p.text:
            found_corrupt.append((i, c, p.text[:80].replace('\n', ' ')))

print(f"\n2. Paragraphs containing corrupted/strange glyphs: {len(found_corrupt)}")
for idx, c, txt in found_corrupt:
    print(f"   P{idx} [char '{c}']: {txt}")

# 3. Check for First Person singular ("I", "my") in a two-author report
first_person = []
for i, p in enumerate(doc.paragraphs):
    # Match standalone 'I', 'my', 'me'
    words = p.text.split()
    singulars = [w for w in words if w in ['I', 'my', 'me', 'mine', 'myself', 'I,', 'my,', 'me,']]
    if singulars and i < 40: # check front matter
        first_person.append((i, singulars, p.text[:80].replace('\n', ' ')))

print(f"\n3. First-person singular in front matter: {len(first_person)}")
for idx, s, txt in first_person:
    print(f"   P{idx} [{s}]: {txt}")

# 4. Check Acknowledgement
ack_p = [p for p in doc.paragraphs if 'ACKNOWLEDGEMENT' in p.text or 'profound gratitude' in p.text]
for p in ack_p:
    print(f"\nAck check: {p.text[:120]}...")

# 5. Check Table data consistency
print("\n5. Checking Tables for formatting / alignment:")
for i, t in enumerate(doc.tables):
    rows = len(t.rows)
    cols = len(t.columns)
    header = [cell.text.strip().replace('\n', ' ') for cell in t.rows[0].cells]
    print(f"   Table {i} ({rows}x{cols}): {' | '.join(header[:4])}...")
