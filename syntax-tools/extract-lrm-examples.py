#!/usr/bin/env python3
"""Extract the numbered examples of the PSS 3.1 LRM from the local knowledge base into .corpus/exNNN.pss.

usage: python3 extract-lrm-examples.py [KB_SECTIONS_DIR] [OUT_DIR]
  KB_SECTIONS_DIR  default: $PSS_KB/kb/sections, else ../../pss-kb/kb/sections (relative to this script)
  OUT_DIR          default: .corpus next to this script (git-ignored: the examples are Accellera LRM content)

The KB keeps each page's layout text; an example is the indented block that precedes its
"Example N—Title" caption. Fragments that continue across pages are appended to the same file.
A few examples are C/SV code or contain prose, so treat corpus results as a smoke test.
"""
import glob, os, re, sys

here = os.path.dirname(os.path.abspath(__file__))
kb = os.environ.get('PSS_KB', os.path.join(here, '..', '..', 'pss-kb'))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(kb, 'kb', 'sections')
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, '.corpus')
if not os.path.isdir(src):
    sys.exit(f'KB sections not found at {src}; pass the path or set PSS_KB')
os.makedirs(out, exist_ok=True)
for old in glob.glob(os.path.join(out, 'ex*.pss')):
    os.remove(old)

fragments = 0
for f in sorted(glob.glob(os.path.join(src, '*.md'))):
    lines = []
    for block in re.findall(r'^````text\n(.*?)^````$', open(f, encoding='utf-8').read(), re.S | re.M):
        lines += block.split('\n')
    for i, line in enumerate(lines):
        m = re.match(r'^\s+Example (\d+)\s*[—-]\s*(.*)$', line)
        if not m:
            continue
        j, code = i - 1, []
        while j >= 0 and (lines[j] == '' or lines[j][:1] in ' \t') and not re.match(r'^\s+Example \d+', lines[j]):
            code.append(lines[j])
            j -= 1
        code.reverse()
        while code and not code[0].strip():
            code.pop(0)
        if not code:
            continue
        indent = min(len(c) - len(c.lstrip()) for c in code if c.strip())
        path = os.path.join(out, f'ex{int(m.group(1)):03d}.pss')
        with open(path, 'a', encoding='utf-8') as o:
            o.write(f'// Example {m.group(1)}: {m.group(2)}\n' + '\n'.join(c[indent:] for c in code) + '\n')
        fragments += 1
print(f'{fragments} fragments -> {len(glob.glob(os.path.join(out, "ex*.pss")))} examples in {out}')
