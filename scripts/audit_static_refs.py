import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
TEMPLATES_DIR = BASE / 'myapp' / 'templates'
STATIC_DIR = BASE / 'myapp' / 'static'

# match {% static 'path' %} or {% static "path" %}
static_tag_re = re.compile(r"\{%\s*static\s+['\"](?P<path>[^'\"]+)['\"]\s*%\}\s*(?P<anchor>#.*)?")

missing = {}
all_refs = set()

for p in TEMPLATES_DIR.rglob('*.html'):
    # skip index.html as requested
    if p.name == 'index.html':
        continue
    text = p.read_text(encoding='utf-8')
    for m in static_tag_re.finditer(text):
        ref = m.group('path')
        all_refs.add(ref)
        # remove any leading slash
        ref_path = STATIC_DIR / ref
        # if ref points to a directory (unlikely), mark missing
        if not ref_path.exists():
            missing.setdefault(str(p.relative_to(BASE)), []).append(ref)

print('Scanned templates (excluding index.html).')
print(f'Total distinct static refs found: {len(all_refs)}')
if missing:
    print('\nMissing files by template:')
    for tpl, refs in missing.items():
        print(f'\n{tpl}:')
        for r in refs:
            print('  -', r)
else:
    print('\nNo missing static files detected for the scanned templates.')

# exit status not required; just print summary
