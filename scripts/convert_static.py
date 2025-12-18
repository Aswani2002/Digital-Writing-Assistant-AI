import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
TEMPLATES_DIR = BASE / 'myapp' / 'templates'

pattern_svg_use = re.compile(r"<use\s+href=\"\.\./assets/(svg/[^\"#]+\.svg)(#.*?)?\">")
pattern_attr = re.compile(r"(?P<prefix>(?:src|href)=\")\.\./assets/(?P<path>[^\"]+)\"")

modified = []

for p in TEMPLATES_DIR.rglob('*.html'):
    text = p.read_text(encoding='utf-8')
    new = text
    if '../assets/' not in text:
        continue
    # ensure {% load static %} at top (only if not present)
    if '{% load static %}' not in new:
        # insert after any leading template tags or at top
        lines = new.splitlines()
        insert_at = 0
        # if first line is a DOCTYPE or html etc, put load static as first line
        # but prefer to add it as the very first line
        lines.insert(0, "{% load static %}")
        new = '\n'.join(lines)
    # Replace <use href="../assets/svg/icon-sprite.svg#id"> occurrences
    def repl_use(m):
        svg_path = m.group(1)
        anchor = m.group(2) or ''
        return f'<use href="{{% static \"assets/{svg_path}\" %}}{anchor}">' 
    new = pattern_svg_use.sub(repl_use, new)
    # Replace src="../assets/..." and href="../assets/..."
    def repl_attr(m):
        path = m.group('path')
        return f"{m.group('prefix')}{{% static '{'assets/' + path}' %}}\""
    new = pattern_attr.sub(repl_attr, new)

    if new != text:
        # backup
        bak = p.with_suffix(p.suffix + '.bak')
        p.write_text(new, encoding='utf-8')
        bak.write_text(text, encoding='utf-8')
        modified.append(str(p.relative_to(BASE)))

print('Modified files:')
for m in modified:
    print(m)
print('\nDone. (Backups saved with .bak extension)')
