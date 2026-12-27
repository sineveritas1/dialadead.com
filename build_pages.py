#!/usr/bin/env python3
"""
build_pages.py — write the static, crawlable pages search engines index.

Why this exists: the app is one index.html that draws everything with JS, and
every show lives at /?date=YYYY-MM-DD. Google sees the raw HTML first — a date
picker and a footer — and nothing links to the ?date= URLs, so it had nothing
to index. This writes plain HTML that needs no JS to read:

    show/YYYY-MM-DD.html   one page per show in shows.json  -> /show/YYYY-MM-DD
    year/YYYY.html         every show that year, linked     -> /year/YYYY
    pages.css              the one stylesheet they share
    sitemap.xml            the homepage, every year and every show

Cloudflare Pages serves foo.html at /foo, so the links below carry no
extension. Each show page links into the player at /?date=…; the player sets
its canonical back to /show/… so the two don't compete in search results.

Generated, not hand-edited — like shows.json. Re-run after rebuilding
shows.json or songs.json and commit the output. Makes no network requests.

Usage:
    python3 build_pages.py
"""
import html, json, os, re, shutil
from collections import defaultdict

SITE = 'https://dialadead.com'
LOGO = 'https://res.cloudinary.com/dmbeoutyi/image/upload/v1774666557/Untitled_design_16_v575qu.png'
BRAND = 'https://res.cloudinary.com/dmbeoutyi/image/upload/w_72,h_72,c_fill,f_auto,q_auto/v1774666557/Untitled_design_16_v575qu.png'
ICON = 'https://res.cloudinary.com/dmbeoutyi/image/upload/w_64,h_64,c_fill/v1774666557/Untitled_design_16_v575qu.png'
MONTHS = ['January','February','March','April','May','June','July','August',
          'September','October','November','December']
JUNK = {'', 'unknown', 'various', 'various - see info file', 'unknown, unknown'}

esc = lambda s: html.escape(s or '', quote=True)
def real(s): return s if (s or '').strip().lower() not in JUNK else ''
def long_date(k):
    y, m, d = map(int, k.split('-')); return f'{MONTHS[m-1]} {d}, {y}'
def where(s): return ', '.join(x for x in (real(s.get('venue')), real(s.get('city'))) if x)

def theme():
    """The homepage's icon font and MIX B colour variables, so every page shares one look."""
    h = open('index.html', encoding='utf-8').read()
    mix = h[h.index('MIX B'):]
    return '\n'.join([re.search(r"@font-face\{font-family:'DadIcons'.*?\}", h).group(0),
                      re.search(r'^:root\{.*?^\}', mix, re.S | re.M).group(0),
                      re.search(r'^html\.purist\{.*?^\}', mix, re.S | re.M).group(0)])

# Used by show/, year/, /data, /agents, /privacy and /terms. Bump V when it changes:
# phones and the edge keep the old file otherwise. The three hand-written pages name it too.
V = 2
HEAD = f"""<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@500;700&family=Unbounded:wght@700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/pages.css?v={V}">
<script>try{{if(localStorage.puristMode)document.documentElement.className='purist'}}catch(e){{}}</script>"""

CSS = """*{margin:0;padding:0;box-sizing:border-box}
:root{color-scheme:dark;--bg:#0a0a0c;--txt:#e4e4e4;--l1:#FF149370;--l2:#00BFFF66;--l3:#39FF143d;--line:rgba(255,255,255,.13);--h2:#ff6dbc;--h1:linear-gradient(180deg,#ffb3dc,#ff45aa)}
html.purist{color-scheme:light;--bg:#fff;--txt:#222;--l1:#CC000038;--l2:#00308740;--l3:#00308730;--line:rgba(0,30,100,.14);--h2:#CC0000;--h1:var(--digit)}
body{background:var(--bg);color:var(--txt);font:500 15px/1.6 var(--fb);display:flex;justify-content:center;padding:10px}
/* the light show stays put while the glass scrolls over it */
body::before{content:'';position:fixed;inset:0;z-index:-1;background:radial-gradient(60% 45% at 0 8%,var(--l1),transparent),radial-gradient(60% 45% at 100% 30%,var(--l2),transparent),radial-gradient(65% 45% at 5% 68%,var(--l3),transparent),radial-gradient(65% 45% at 100% 95%,var(--l1),transparent)}
.machine{width:100%;max-width:640px;background:var(--panel);border-radius:32px;padding:22px 20px 28px;box-shadow:var(--panel-sh)}
a{color:var(--c);text-decoration:none}a:hover{text-decoration:underline}
:focus-visible{outline:2px solid var(--c);outline-offset:2px;border-radius:6px}
.brand,.brand:hover{display:flex;align-items:center;gap:10px;width:max-content;margin-bottom:16px;font:800 17px/1.25 var(--fd);color:var(--b);text-decoration:none}
.brand img{width:36px;height:36px;filter:drop-shadow(0 3px 4px rgba(0,0,0,.35))}
html.purist .brand{color:#CC0000}
html.purist .brand img{content:url(https://res.cloudinary.com/dmbeoutyi/image/upload/w_72,h_72,c_fill,f_auto,q_auto/v1774725492/Untitled_design_21_aakkji.png)}
.crumbs{font-size:13px;color:var(--dim);margin-bottom:12px}
h1{font:800 clamp(20px,5.6vw,27px)/1.25 var(--fd);margin-bottom:8px;text-wrap:balance;background:var(--h1);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
h2{font:700 14px/1.35 var(--fd);color:var(--b);margin:24px 0 10px}
.where{color:var(--c);font-size:16px}.meta{color:var(--b);font-size:14px;margin-top:2px}
.play,button{display:inline-block;border:0;border-radius:22px;background:var(--gloss),var(--a);color:var(--on);font:700 15px/1.3 var(--fd);padding:13px 22px;box-shadow:var(--pri-sh);cursor:pointer;transition:transform .12s,filter .12s}
.play{margin:18px 0 6px}.play:hover,button:hover{filter:brightness(1.08);text-decoration:none}.play:active,button:active{transform:translateY(1px) scale(.98)}
ul{list-style:none}.songs,.shows{background:var(--well);box-shadow:var(--well-sh);border-radius:18px;padding:12px 16px}
.meta+.shows{margin-top:14px}
.songs{columns:2;column-gap:16px}.songs li{break-inside:avoid;padding:1px 0}
.shows li{padding:8px 0;border-bottom:1px solid var(--line)}.shows li:last-child{border:0}.shows .v{color:var(--dim)}
.nav{display:flex;justify-content:space-between;gap:10px;margin-top:22px}
.nav a,.years>*{background:var(--key);box-shadow:var(--key-sh);border-radius:14px;padding:8px 13px;font-size:14px}
.years{display:flex;flex-wrap:wrap;gap:8px}.years>*{border-radius:12px;padding:5px 11px;color:var(--ink)}.years span{background:var(--gloss),var(--a);color:var(--on)}
.nav a:hover,.years a:hover{filter:brightness(1.1);text-decoration:none}
p{margin-top:12px}p a,.doc li a,.doc dd a{text-decoration:underline;text-underline-offset:2px;overflow-wrap:anywhere}.foot{margin-top:26px;font-size:13px;color:var(--dim);text-align:center}
/* long reads: /agents /data /privacy /terms */
.doc{max-width:760px;font-size:16px;padding:26px clamp(18px,4.5vw,36px) 36px}
.doc h1{font-size:clamp(24px,6.2vw,36px);line-height:1.2;margin-bottom:12px;padding-bottom:2px;background:var(--title);-webkit-background-clip:text;background-clip:text}
.doc h2{font-size:18px;color:var(--h2);margin:38px 0 10px}
.doc :is(p,ul,ol,dl){margin:0 0 12px}.doc :is(ul,ol){list-style:disc;padding-left:22px}.doc li{margin-bottom:7px}.doc li::marker{color:var(--a)}
code,pre{font-family:ui-monospace,Menlo,Consolas,monospace;background:var(--well);color:var(--b)}
code{border-radius:7px;padding:2px 7px;font-size:.9em;overflow-wrap:anywhere}
pre{border-radius:16px;box-shadow:var(--well-sh);padding:15px 17px;overflow-x:auto;margin-bottom:14px;font-size:14px;line-height:1.5}
.addr{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:18px 0}.addr code{font-size:17px;padding:12px 17px;border-radius:18px;box-shadow:var(--well-sh)}
dt{color:var(--b);font-weight:700}dd{margin:0 0 11px}
@media(max-width:420px){.songs{columns:1}}"""

def page(title, desc, path, body, ld=None):
    url = SITE + path
    lds = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n' if ld else ''
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<link rel="icon" type="image/png" sizes="64x64" href="{ICON}">
<meta name="theme-color" content="#39FF14">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{LOGO}">
<meta property="og:site_name" content="DIAL·A·DEAD">
<meta name="twitter:card" content="summary">
{lds}{HEAD}
</head>
<body>
<main class="machine">
<a class="brand" href="/"><img src="{BRAND}" alt="" width="36" height="36">DIAL·A·DEAD</a>
{body}
<div class="foot"><a href="/">DIAL·A·DEAD</a> · Grateful Dead time machine · audio streams free from <a href="https://archive.org/details/GratefulDead">Archive.org</a><br><a href="https://neondeadhead.com">Fan-made site</a></div>
</main>
</body>
</html>
"""

def year_links(years, cur=None):
    return '<div class="years">' + ''.join(
        f'<span>{y}</span>' if y == cur else f'<a href="/year/{y}">{y}</a>' for y in years) + '</div>'

def songs_by_date():
    try: s = json.load(open('songs.json'))
    except (OSError, ValueError): return {}
    out = defaultdict(list)
    for song, idx in s['s'].items():
        for i in idx.split(','): out[s['d'][int(i, 36)]].append(song)
    return {k: sorted(v, key=str.lower) for k, v in out.items()}

def show_page(k, s, prev, nxt, songs):
    y = k[:4]; ld_date = long_date(k); w = where(s); sbd = s.get('type') == 'sbd'
    rec = 'Soundboard' if sbd else 'Audience'
    title = f'Grateful Dead {ld_date}' + (f' — {w}' if w else '') + ' | DIAL·A·DEAD'
    desc = (f'Stream the Grateful Dead concert from {ld_date}' + (f' at {w}' if w else '')
            + f'. {rec} recording, free from Archive.org' + (f' — {len(songs)} songs incl. '
            + ', '.join(songs[:3]) if songs else '') + '.')
    body = [f'<div class="crumbs"><a href="/">Home</a> › <a href="/year/{y}">{y}</a> › {esc(ld_date)}</div>',
            f'<h1>Grateful Dead — {esc(ld_date)}</h1>']
    if w: body.append(f'<div class="where">{esc(w)}</div>')
    body.append(f'<div class="meta">{rec} recording · Archive.org</div>')
    body.append(f'<a class="play" href="/?date={k}">▶ PLAY THIS SHOW</a>')
    if songs:
        body.append(f'<h2>SONGS PLAYED · A–Z ({len(songs)})</h2><ul class="songs">'
                    + ''.join(f'<li>{esc(x)}</li>' for x in songs) + '</ul>')
    body.append(f'<p>Every recording Archive.org holds for this night — soundboards, matrixes and '
                f'audience tapes — is selectable in the player. Source: '
                f'<a href="https://archive.org/details/{esc(s["id"])}">{esc(s["id"])}</a>.</p>')
    body.append('<div class="nav">'
                + (f'<a href="/show/{prev}">← {esc(long_date(prev))}</a>' if prev else '<span></span>')
                + (f'<a href="/show/{nxt}">{esc(long_date(nxt))} →</a>' if nxt else '<span></span>') + '</div>')
    ld = {'@context': 'https://schema.org', '@type': 'MusicEvent',
          'name': f'Grateful Dead — {ld_date}', 'startDate': k, 'endDate': k,
          'description': desc, 'image': LOGO,
          'eventStatus': 'https://schema.org/EventScheduled',
          'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
          'performer': {'@type': 'MusicGroup', 'name': 'Grateful Dead'},
          'location': {'@type': 'Place', 'name': real(s.get('venue')) or 'Unknown venue',
                       'address': real(s.get('city')) or 'Unknown'},
          'url': f'{SITE}/show/{k}'}
    return page(title, desc, f'/show/{k}', '\n'.join(body), ld)

def year_page(y, keys, shows, years):
    i = years.index(y); prev = years[i-1] if i else None; nxt = years[i+1] if i+1 < len(years) else None
    title = f'Grateful Dead {y} Shows — Stream All {len(keys)} Concerts | DIAL·A·DEAD'
    desc = (f'All {len(keys)} Grateful Dead concerts from {y}, free to stream from Archive.org: '
            f'{", ".join(long_date(k) for k in keys[:3])} and more.')
    items = ''.join(f'<li><a href="/show/{k}">{esc(long_date(k))}</a>'
                    + (f' <span class="v">— {esc(where(shows[k]))}</span>' if where(shows[k]) else '')
                    + '</li>' for k in keys)
    body = (f'<div class="crumbs"><a href="/">Home</a> › {y}</div>'
            f'<h1>Grateful Dead {y} Shows</h1>'
            f'<div class="meta">{len(keys)} shows · tap one to read about it and stream it</div>'
            f'<ul class="shows">{items}</ul>'
            '<div class="nav">'
            + (f'<a href="/year/{prev}">← {prev}</a>' if prev else '<span></span>')
            + (f'<a href="/year/{nxt}">{nxt} →</a>' if nxt else '<span></span>') + '</div>'
            f'<h2>ALL YEARS</h2>{year_links(years, y)}')
    return page(title, desc, f'/year/{y}', body)

def main():
    shows = json.load(open('shows.json')); keys = sorted(shows); songs = songs_by_date()
    by_year = defaultdict(list)
    for k in keys: by_year[k[:4]].append(k)
    years = sorted(by_year)
    with open('pages.css', 'w', encoding='utf-8') as f: f.write(theme() + '\n' + CSS + '\n')
    for d in ('show', 'year'):
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for i, k in enumerate(keys):
        with open(f'show/{k}.html', 'w') as f:
            f.write(show_page(k, shows[k], keys[i-1] if i else None,
                              keys[i+1] if i+1 < len(keys) else None, songs.get(k, [])))
    for y in years:
        with open(f'year/{y}.html', 'w') as f: f.write(year_page(y, by_year[y], shows, years))
    urls = ['/', '/agents', '/data'] + [f'/year/{y}' for y in years] + [f'/show/{k}' for k in keys]
    with open('sitemap.xml', 'w') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + ''.join(f'  <url><loc>{SITE}{u}</loc></url>\n' for u in urls) + '</urlset>\n')
    print(f'wrote {len(keys)} show pages, {len(years)} year pages, sitemap with {len(urls)} URLs')

if __name__ == '__main__':
    main()
