#!/usr/bin/env python3
"""Build the translated sites from the English pages.

    python3 tools/build_i18n.py        (run from the repo root)

English pages in the repo root are the source. Output folders:
    /cn/ Chinese   /es/ Spanish   /ru/ Russian   /fa/ Persian (RTL)   /ar/ Arabic (RTL)
Strings: tools/zh_dict.py (Chinese) and tools/i18n/<lang>.txt (id<TAB>text, ids from
tools/i18n/keys.json). Script strings: tools/i18n/js_strings.py.
The script also refreshes the language menu + hreflang tags on the English pages and
regenerates css/site.rtl.css (needs `npx rtlcss`; skipped if node is unavailable)."""
import re, os, sys, json, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'i18n'))
import zh_dict
from js_strings import JS_T, JS_CODE
SITE = 'https://www.lpseaspark.com'
PAGES = ['index', 'inventory', 'specs', 'cases', 'news', 'about']
# code: (folder, html lang, menu name, short label, rtl)
LANGS = {'en': ('', 'en', 'English', 'EN', False), 'zh': ('cn', 'zh-CN', '中文', '中文', False),
         'es': ('es', 'es', 'Español', 'ES', False), 'ru': ('ru', 'ru', 'Русский', 'RU', False),
         'fa': ('fa', 'fa', 'فارسی', 'FA', True), 'ar': ('ar', 'ar', 'العربية', 'AR', True)}
FONTS = {
 'ru': 'family=Roboto+Condensed:wght@500;600;700;800&family=Roboto:wght@400;500;700&family=IBM+Plex+Mono:wght@400;500;600&family=Barlow+Condensed:wght@800',
 'fa': 'family=Vazirmatn:wght@400;500;600;700;800&family=Barlow+Condensed:wght@600;700;800',
 'ar': 'family=Vazirmatn:wght@400;500;600;700;800&family=Barlow+Condensed:wght@600;700;800'}
KEYS = json.load(open(f'{HERE}/i18n/keys.json', encoding='utf-8'))
SKIP = re.compile(r'''^(?:[\d\s.,:;/×x+\-–—·°′%()&<>™®]|&[a-z]+;|\b(?:kW|MW|kVA|Hz|rpm|V|L|g/kWh|m|km|h|WhatsApp|LP|SeaSpark|SEASPARK|Cat|CAT|Caterpillar|Cummins|MTU|MWM|Jenbacher|Sulzer|Perkins|MAN|Kawasaki|Yuchai|Weichai|EPC|AEO|ISO|HFO|Facebook|Instagram|X|Wain|Sadra|Alex|SS|Gas|VIDEO|Marine|GS|No|R|N|E|Germany|USA)\b|[A-Z0-9]+[A-Za-z0-9\-]*\d[A-Za-z0-9\-]*|[A-Z]{1,6}\b|[\w.]+@[\w.]+)+$''')
KEEP = {'Jichai', '400V / 6.3kV / 10.5kV', '6270ZLCD-1（HFO)', 'Solar Turbines', 'CSIC Henan Diesel'}   # names kept as they are
GLOBE = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><circle cx="10" cy="10" r="7.5"/><path d="M2.5 10h15M10 2.5c2.4 2.2 2.4 12.8 0 15M10 2.5c-2.4 2.2-2.4 12.8 0 15"/></svg>'
CHEV = '<svg class="cv" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m2.5 4.5 3.5 3.5 3.5-3.5"/></svg>'
LANG_RE = re.compile(r'<div class="lang".*?</div>(?=\s*<a class="btn btn-orange")', re.S)
ALT_RE = re.compile(r'(?:<link rel="alternate" hreflang="[^"]+" href="[^"]+">\n)+')

def url(lang, page): 
    d = LANGS[lang][0]; f = '' if page == 'index' else page + '.html'
    return f'{SITE}/{d + "/" if d else ""}{f}'
def rel(cur, lang, page):
    d = LANGS[lang][0]; up = '../' if LANGS[cur][0] else ''
    return f'{up}{d + "/" if d else ""}{page}.html'
def switch(cur, page):
    items = ''.join(f'<li><a href="{rel(cur, l, page)}" hreflang="{v[1]}" lang="{v[1]}"' + (' class="on" aria-current="true"' if l == cur else '') + f'>{v[2]}</a></li>' for l, v in LANGS.items())
    return f'<div class="lang"><button type="button" aria-haspopup="true" aria-label="Language">{GLOBE}<span>{LANGS[cur][3]}</span>{CHEV}</button><ul>{items}</ul></div>'
def alternates(page):
    return ''.join(f'<link rel="alternate" hreflang="{v[1]}" href="{url(l, page)}">\n' for l, v in LANGS.items()) + f'<link rel="alternate" hreflang="x-default" href="{url("en", page)}">\n'

def load(lang):
    if lang == 'zh': return dict(zh_dict.D), dict(zh_dict.ATTR)
    d = {}
    for line in open(f'{HERE}/i18n/{lang}.txt', encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip(): continue
        i, t = line.split('\t', 1); d[KEYS[int(i)]] = t
    return d, {}

def build(lang, page, D, ATTR, missing):
    folder, hl, _, _, rtl = LANGS[lang]
    src = open(f'{ROOT}/{page}.html', encoding='utf-8').read()
    def tr(text):
        t = text.strip()
        if not t: return text
        if t in D: return text.replace(t, D[t])
        if re.search(r'[A-Za-z]{2}', t) and not SKIP.match(t) and '\x00' not in t and t not in KEEP: missing.setdefault(t, page)
        return text
    def attrs(tag):
        def f(m):
            v = m.group(2)
            if v in ATTR: return f'{m.group(1)}="{ATTR[v]}"'
            if v in D: return f'{m.group(1)}="{D[v]}"'
            return m.group(0)
        return re.sub(r'\b(alt|aria-label|content|title|placeholder)="([^"]+)"', f, tag)
    paths = lambda s: re.sub(r'''(["'`(=,]\s*)(images|videos|css)/''', r'\1../\2/', s)
    src = LANG_RE.sub(lambda m: '\x00LANG\x00', src, count=1)
    parts = re.split(r'(<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->|<[^>]+>)', src, flags=re.S)
    out = []
    for p in parts:
        if p.startswith('<script'):
            if page == 'inventory' and 'const UNITS' in p:
                for a, b in JS_CODE:
                    assert a in p, (lang, a[:60]); p = p.replace(a, b)
                p = p.replace('__T__', json.dumps(JS_T[lang], ensure_ascii=False))
            out.append(paths(p))
        elif p.startswith('<!--') or p.startswith('<style'): out.append(p)
        elif p.startswith('<'): out.append(paths(attrs(p)))
        else: out.append(tr(p))
    html = ''.join(out).replace('\x00LANG\x00', switch(lang, page))
    html = html.replace('<html lang="en">', f'<html lang="{hl}"' + (' dir="rtl">' if rtl else '>'))
    if lang in FONTS:
        html = re.sub(r'(fonts\.googleapis\.com/css2\?)[^"]+(&display=swap")', lambda m: m.group(1) + FONTS[lang] + m.group(2), html)
    if rtl: html = html.replace('href="../css/site.css"', 'href="../css/site.rtl.css"')
    os.makedirs(f'{ROOT}/{folder}', exist_ok=True)
    open(f'{ROOT}/{folder}/{page}.html', 'w', encoding='utf-8').write(html)

# 1) refresh language menu + hreflang on the English source pages
for page in PAGES:
    f = f'{ROOT}/{page}.html'; s = open(f, encoding='utf-8').read()
    assert LANG_RE.search(s) and ALT_RE.search(s), page
    s = LANG_RE.sub(lambda m: switch('en', page), s, count=1)
    s = ALT_RE.sub(lambda m: alternates(page), s, count=1)
    open(f, 'w', encoding='utf-8').write(s)
# 2) RTL stylesheet
RTLCSS = os.environ.get('RTLCSS') or shutil.which('rtlcss')   # npm install rtlcss
if RTLCSS:
    r = subprocess.run([RTLCSS, f'{ROOT}/css/site.css', f'{ROOT}/css/site.rtl.css'], capture_output=True, text=True)
    if r.returncode == 0:
        open(f'{ROOT}/css/site.rtl.css', 'a', encoding='utf-8').write('\n' + open(f'{HERE}/rtl_extra.css', encoding='utf-8').read())
    else: print('rtlcss failed, keeping existing site.rtl.css:', r.stderr[:200])
else: print('rtlcss not found: css/site.rtl.css not regenerated (set RTLCSS=/path/to/rtlcss)')
# 3) translated pages
for lang in LANGS:
    if lang == 'en': continue
    D, ATTR = load(lang); missing = {}
    for page in PAGES: build(lang, page, D, ATTR, missing)
    print(f'{lang}: built' + (f', {len(missing)} untranslated' if missing else ''))
    for k, v in missing.items(): print(f'    [{v}] {k!r}')
