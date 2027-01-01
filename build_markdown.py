#!/usr/bin/env python3
"""Write a plain Markdown copy of every page in sitemap.xml, for AI agents.

/show/1977-05-08 -> show/1977-05-08.md. The copy is made from the finished HTML,
so the two can't disagree. The homepage is an app, so its copy is llms.txt.
Run by build_pages.py and build_data.py. No network. Don't hand-edit the output.

Two URL rewrite rules in the Cloudflare dashboard hand these out at the normal
address when a request says "Accept: text/markdown" (see CLAUDE.md).
"""
import glob, html, os, re
from html.parser import HTMLParser

SITE = 'https://dialadead.com'
VOID = {'option', 'br', 'img', 'input', 'meta', 'link', 'hr'}
SKIP = {'script', 'style', 'button', 'datalist', 'select', 'input', 'label', 'img', 'svg'}
SKIP_CLASS = {'brand', 'foot', 'bars', 'ax', 'plot', 'dots', 'ring', 'map'}          # page furniture and drawn charts
BLOCK = {'p', 'div', 'ul', 'ol', 'dl', 'table', 'details', 'section'}
HEAD = {'h1': '# ', 'h2': '## ', 'h3': '### ', 'summary': '### '}


class MD(HTMLParser):
    def __init__(s, base):
        super().__init__(convert_charrefs=True)
        s.o, s.base, s.on, s.skip, s.st, s.row, s.pre, s.gap, s.bar = [], base, 0, 0, [], None, 0, 0, []

    def w(s, t):
        if s.gap and t[:1].isalnum(): t = ' ' + t               # <b>253</b>nights sits on two lines on the page
        if t: s.gap = 0
        s.o.append(t)
    def space(s):
        if s.o and s.o[-1][-1:].isalnum() or s.o and s.o[-1][-1:] == '.': s.o.append(' ')

    def handle_starttag(s, t, at):
        a = dict(at)
        if t == 'main': s.on = 1; return
        if not s.on: return
        if s.skip:
            m = re.match(r'(\d{4}): (\d+)$', a.get('title') or '')     # a year chart becomes a line of numbers
            if m and m[2] != '0': s.bar.append(f'{m[1]}: {m[2]}')
            if t not in VOID: s.skip += 1
            return
        if t == 'input' and a.get('value'): s.w('\n\nShown here: ' + a['value'] + '\n\n'); return
        if t in SKIP or SKIP_CLASS & set((a.get('class') or '').split()):
            if t not in VOID: s.skip = 1
            return
        if t == 'br': s.w('\n'); return
        if t in VOID: return
        s.st.append((t, a.get('href')))
        if t in ('b', 'span', 'small'): s.space()
        if t in HEAD: s.w('\n\n' + HEAD[t])
        elif t == 'li': s.w('\n- ')
        elif t == 'dt': s.w('\n\n**')
        elif t == 'dd': s.w('\n')
        elif t == 'pre': s.w('\n\n```\n'); s.pre = 1
        elif t == 'code' and not s.pre: s.w('`')
        elif t == 'b' and s.row is None: s.w('**')
        elif t == 'a' and a.get('href'): s.w('\x01[')
        elif t == 'table': s.w('\n\n'); s.first = 1
        elif t == 'tr': s.row = 0; s.w('\n|')
        elif t in ('td', 'th'): s.w(' '); s.row += 1
        elif t in BLOCK: s.w('\n\n')

    def handle_endtag(s, t):
        if t == 'main': s.on = 0; return
        if not s.on or t in VOID: return
        if s.skip:
            s.skip -= 1
            if not s.skip and s.bar: s.w('\n\n' + ', '.join(s.bar) + '\n\n'); s.bar = []
            return
        href = s.st.pop()[1] if s.st else None
        if t in HEAD: s.w('\n\n')
        elif t == 'dt': s.w('**')
        elif t == 'pre': s.w('\n```\n\n'); s.pre = 0
        elif t == 'code' and not s.pre: s.w('`')
        elif t == 'b' and s.row is None: s.w('**'); s.gap = 1
        elif t == 'a' and href:
            h = href if re.match(r'[a-z]+:', href) else SITE + (href if href[0] == '/' else s.base + href)
            s.w('](' + h.replace(' ', '%20').replace('(', '%28').replace(')', '%29') + ')\x01')
        elif t in ('td', 'th'): s.w(' |')
        elif t in ('span', 'small'): s.gap = 1; return
        elif t == 'tr':
            if s.first: s.w('\n|' + ' --- |' * s.row); s.first = 0
            s.row = None
        elif t in BLOCK: s.w('\n\n')

    def handle_data(s, d):
        if s.on and not s.skip: s.w(d if s.pre else re.sub(r'\s+', ' ', d))


def convert(page, path):
    p = MD(path); p.feed(page); p.close()
    assert not p.st and not p.skip, f'unbalanced tags in {path}'
    t = ''.join(p.o)
    t = re.sub(r'\x01+\s*\x01+', ' · ', t).replace('\x01', '')   # links side by side need something between them
    t = re.sub(r'(?m)^[ \t]+|[ \t]+$', '', t) if '```' not in t else re.sub(r'(?m)[ \t]+$', '', t)
    t = re.sub(r'\*\*\s*\*\*', '', t)
    t = re.sub(r'\n{3,}', '\n\n', t).strip()
    return t + f'\n\n---\nSource: {SITE}{path} · Dial-A-Dead, a free fan-made Grateful Dead player. More for agents: {SITE}/llms.txt\n'


def main():
    urls = re.findall(rf'<loc>{re.escape(SITE)}([^<]*)</loc>', open('sitemap.xml').read()) + ['/privacy', '/terms']
    made = set()
    for u in urls:
        if u == '/': f, t = 'index.md', open('llms.txt', encoding='utf-8').read()
        else: f, t = u[1:] + '.md', convert(open(html.unescape(u)[1:] + '.html', encoding='utf-8').read(), u)
        with open(f, 'w', encoding='utf-8') as o: o.write(t)
        made.add(f)
    for d in ('show', 'year', 'song', 'venue', 'connections'):      # drop copies of pages that are gone
        for f in glob.glob(d + '/*.md'):
            if f not in made: os.remove(f)
    print(f'wrote {len(made)} Markdown copies')


if __name__ == '__main__':
    main()
