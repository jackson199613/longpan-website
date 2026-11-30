#!/usr/bin/env python3
"""Build the Chinese site (/cn/*.html) from the English pages.
Usage: python3 tools/build_cn.py   (run from repo root)
Text comes from tools/zh_dict.py; anything untranslated is listed at the end."""
import re, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from zh_dict import D, ATTR, JS, RAW
ROOT = os.path.join(os.path.dirname(__file__), '..')
PAGES = ['index', 'inventory', 'specs', 'cases', 'about']
SKIP = re.compile(r'''^(?:[\d\s.,:;/×x+\-–—·°′%()&<>™®]|&[a-z]+;|\b(?:kW|MW|kVA|Hz|rpm|V|L|g/kWh|m|km|h|WhatsApp|LP|SeaSpark|SEASPARK|Cat|CAT|Caterpillar|Cummins|MTU|MWM|Jenbacher|Sulzer|Perkins|MAN|Kawasaki|Yuchai|Weichai|EPC|AEO|ISO|HFO|Facebook|Instagram|X|Wain|Sadra|Alex|SS|Gas|VIDEO|Marine|GS|No|R|N|E|Germany|USA)\b|[A-Z0-9]+[A-Za-z0-9\-]*\d[A-Za-z0-9\-]*|[A-Z]{1,6}\b|[\w.]+@[\w.]+)+$''')
missing = {}

def tr(text, page):
    t = text.strip()
    if not t: return text
    if t in D: return text.replace(t, D[t])
    if re.search(r'[A-Za-z]{2}', t) and not SKIP.match(t): missing.setdefault(t, page)
    return text

def attrs(tag, page):
    def f(m):
        v = m.group(2)
        if v in ATTR: return f'{m.group(1)}="{ATTR[v]}"'
        if v in D: return f'{m.group(1)}="{D[v]}"'
        if re.search(r'[a-z]{3}', v) and m.group(1) != 'content' or (m.group(1) == 'content' and ' ' in v and 'width=' not in v):
            missing.setdefault('@' + v, page)
        return m.group(0)
    return re.sub(r'\b(alt|aria-label|content|title|placeholder)="([^"]+)"', f, tag)

def paths(s):
    s = re.sub(r'''(["'`(=,]\s*)(images|videos|css)/''', r'\1../\2/', s)
    return s

def build(page):
    src = open(f'{ROOT}/{page}.html', encoding='utf-8').read()
    for a, b in RAW.get(page, []) + RAW.get('*', []):
        assert a in src, (page, a[:60]); src = src.replace(a, b)
    parts = re.split(r'(<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->|<[^>]+>)', src, flags=re.S)
    out = []
    for p in parts:
        if p.startswith('<script'):
            for a, b in JS.get(page, []):
                assert a in p or not a.startswith('!'), (page, a[:50])
                if a in p: p = p.replace(a, b)
            out.append(paths(p))
        elif p.startswith('<!--') or p.startswith('<style'): out.append(p)
        elif p.startswith('<'): out.append(paths(attrs(p, page)))
        else: out.append(tr(p, page))
    html = ''.join(out)
    html = html.replace('<html lang="en">', '<html lang="zh-CN">')
    os.makedirs(f'{ROOT}/cn', exist_ok=True)
    open(f'{ROOT}/cn/{page}.html', 'w', encoding='utf-8').write(html)

for p in PAGES: build(p)
if missing:
    print(f'{len(missing)} untranslated strings:')
    for k, v in missing.items(): print(f'  [{v}] {k!r}')
else: print('cn/ built, nothing untranslated')
