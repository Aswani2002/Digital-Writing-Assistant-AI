from pathlib import Path
BASE = Path(__file__).resolve().parents[1]
TEMPLATES_DIR = BASE / 'myapp' / 'templates'

found = []
for p in TEMPLATES_DIR.rglob('*.html'):
    if p.suffixes and '.bak' in ''.join(p.suffixes):
        continue
    text = p.read_text(encoding='utf-8')
    if '../assets/' in text:
        found.append(str(p.relative_to(BASE)))

if not found:
    print('No remaining ../assets/ occurrences in .html templates')
else:
    print('Files still containing ../assets/:')
    for f in found:
        print(f)
