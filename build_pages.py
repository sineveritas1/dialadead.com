#!/usr/bin/env python3
"""
build_pages.py — write the static, crawlable pages search engines index.

Why this exists: the app is one index.html that draws everything with JS, and
every show lives at /?date=YYYY-MM-DD. Google sees the raw HTML first — a date
picker and a footer — and nothing links to the ?date= URLs, so it had nothing
to index. This writes plain HTML that needs no JS to read:

    show/YYYY-MM-DD.html   one page per show in shows.json  -> /show/YYYY-MM-DD
    show/YYYY-MM-DD.html   also one per night with a setlist and no recording (setlist_pages.py)
    shows.html             every night, the setlists and the free API on one page -> /shows
    year/YYYY.html         every show that year, linked     -> /year/YYYY
    song/NAME.html         one page per song: counts, years, longest, every night -> /song/NAME
    songs.html             every song, A-Z                  -> /songs
    pages.css              the one stylesheet they share
    sitemap.xml            the homepage, every year, song and show
    today/MM.json          nights by month and day, for the daily feed (build_today.py)

Cloudflare Pages serves foo.html at /foo, so the links below carry no
extension. Each show page links into the player at /?date=…; the player sets
its canonical back to /show/… so the two don't compete in search results.

Generated, not hand-edited — like shows.json. Re-run after rebuilding
shows.json, songs.json or longest.json and commit the output. Makes no network requests.

Usage:
    python3 build_pages.py
"""
import html, json, os, re, shutil
from show_fixes import concert
from collections import defaultdict
from datetime import date
from urllib.parse import quote_plus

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
def short_date(k):
    y, m, d = map(int, k.split('-')); return f'{MONTHS[m-1][:3]} {d}, {y}'
def num_date(k):
    """10/31/80: how most people type a show into Google, so it leads the title and heading of every show page."""
    y, m, d = map(int, k.split('-')); return f'{m}/{d}/{y % 100}'
def show_title(k, w, sets):
    return f'Grateful Dead {num_date(k)}{" setlist" if sets else ""} — {long_date(k)}' + (f', {w}' if w else '') + ' | DIAL·A·DEAD'
def show_h1(k): return f'<h1>Grateful Dead {num_date(k)} <span class="day">{esc(long_date(k))}</span></h1>'
def where(s): return ', '.join(x for x in (real(s.get('venue')), real(s.get('city'))) if x)

# Our own copies of the fonts (fonts/, SIL Open Font License). The homepage lists its own in index.html.
FONTS = """@font-face{font-family:'Outfit';font-weight:500;font-display:swap;src:url(/fonts/outfit-ext-v15.woff2) format('woff2');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C4,U+2113,U+2C60-2C7F,U+A720-A7FF}
@font-face{font-family:'Outfit';font-weight:500;font-display:swap;src:url(/fonts/outfit-v15.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
@font-face{font-family:'Outfit';font-weight:700;font-display:swap;src:url(/fonts/outfit-ext-v15.woff2) format('woff2');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C4,U+2113,U+2C60-2C7F,U+A720-A7FF}
@font-face{font-family:'Outfit';font-weight:700;font-display:swap;src:url(/fonts/outfit-v15.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
@font-face{font-family:'Unbounded';font-weight:700;font-display:swap;src:url(/fonts/unbounded-ext-v12.woff2) format('woff2');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C4,U+2113,U+2C60-2C7F,U+A720-A7FF}
@font-face{font-family:'Unbounded';font-weight:700;font-display:swap;src:url(/fonts/unbounded-v12.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
@font-face{font-family:'Unbounded';font-weight:800;font-display:swap;src:url(/fonts/unbounded-ext-v12.woff2) format('woff2');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C4,U+2113,U+2C60-2C7F,U+A720-A7FF}
@font-face{font-family:'Unbounded';font-weight:800;font-display:swap;src:url(/fonts/unbounded-v12.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
"""

def theme():
    """The homepage's icon font and MIX B colour variables, so every page shares one look."""
    h = open('index.html', encoding='utf-8').read()
    mix = h[h.index('MIX B'):]
    return FONTS + '\n'.join([re.search(r"@font-face\{font-family:'DadIcons'.*?\}", h).group(0),
                      re.search(r'^:root\{.*?^\}', mix, re.S | re.M).group(0),
                      re.search(r'^html\.purist\{.*?^\}', mix, re.S | re.M).group(0)])

# Used by show/, year/, /data, /agents, /privacy and /terms. Bump V when it changes:
# phones and the edge keep the old file otherwise. The three hand-written pages name it too.
V = 14
HEAD = f"""<link rel="preload" href="/fonts/outfit-v15.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/unbounded-v12.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/pages.css?v={V}">
<script>/* one look everywhere: neon, purist or read, from the same two settings as the homepage's theme button */
function look(){{let k='';try{{k=localStorage.readMode?'read':localStorage.puristMode?'purist':''}}catch(e){{}}const c=document.documentElement.classList,b=document.querySelector('.easy');c.remove('read','purist');if(k)c.add(k);document.querySelector('meta[name=color-scheme]').content=k==='purist'?'only light':'only dark';if(b)b.setAttribute('aria-pressed',k==='read')}}
/* play links open the player in a tab of its own, always the same one, so you keep your place and two shows never play at once */
if(window.name==='dad-player')window.name='';
addEventListener('click',e=>{{const a=e.target.closest&&e.target.closest('a[href^="/?"]');if(a)a.target='dad-player'}},true);
function easyRead(){{try{{localStorage.readMode=localStorage.readMode?'':'1'}}catch(e){{}}look()}}
look();for(const e of ['DOMContentLoaded','pageshow','storage'])addEventListener(e,look)</script>"""
# The switch at the top of every page but the homepage: plain colours and roomier text.
EASY = '<button class="easy" type="button" aria-pressed="false" onclick="easyRead()">Easy read</button>'

CSS = """*{margin:0;padding:0;box-sizing:border-box}
:root{color-scheme:only dark;--bg:#0a0a0c;--txt:#e4e4e4;--l1:#FF149370;--l2:#00BFFF66;--l3:#39FF143d;--line:rgba(255,255,255,.13);--h2:#ff6dbc;--h1:linear-gradient(180deg,#ffb3dc,#ff45aa)}
html.purist{color-scheme:only light;--bg:#fff;--txt:#222;--l1:#CC000038;--l2:#00308740;--l3:#00308730;--line:rgba(0,30,100,.14);--h2:#CC0000;--h1:var(--digit)}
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
h1 .day{display:block;font-size:.6em;margin-top:4px}
h2{font:700 14px/1.35 var(--fd);color:var(--b);margin:24px 0 10px}
.where{color:var(--c);font-size:16px}.meta{color:var(--b);font-size:14px;margin-top:2px}
.play,button{display:inline-block;border:0;border-radius:22px;background:var(--gloss),var(--a);color:var(--on);font:700 15px/1.3 var(--fd);padding:13px 22px;box-shadow:var(--pri-sh);cursor:pointer;transition:transform .12s,filter .12s}
.play{margin:18px 0 6px}.play:hover,button:hover{filter:brightness(1.08);text-decoration:none}.play:active,button:active{transform:translateY(1px) scale(.98)}
li{overflow-wrap:anywhere}ul{list-style:none}.songs,.shows{background:var(--well);box-shadow:var(--well-sh);border-radius:18px;padding:12px 16px}
.meta+.shows{margin-top:14px}
.songs{columns:2;column-gap:16px}.songs li{break-inside:avoid;padding:1px 0}
.shows li{padding:8px 0;border-bottom:1px solid var(--line)}.shows li:last-child{border:0}.shows .v{color:var(--dim)}
.nav{display:flex;justify-content:space-between;gap:10px;margin-top:22px}
.nav a,.years>*{background:var(--key);box-shadow:var(--key-sh);border-radius:14px;padding:8px 13px;font-size:14px}
.years{display:flex;flex-wrap:wrap;gap:8px}.years>*{border-radius:12px;padding:5px 11px;color:var(--ink)}.years span{background:var(--gloss),var(--a);color:var(--on)}
.nav a:hover,.years a:hover{filter:brightness(1.1);text-decoration:none}
.set{margin-top:8px}.set li{padding:3px 0;border:0}.songs a,.set a{color:inherit}.songs .v{color:var(--dim)}
.facts{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:18px 0 4px}.facts b{display:block;color:var(--ink);font-size:clamp(16px,4.4vw,21px);line-height:1.25}.facts span{font-size:13px;color:var(--dim)}
.bars{display:flex;height:120px;border-bottom:1px solid var(--line)}.bars i{flex:1;display:flex;align-items:flex-end;justify-content:center}
.bars b{display:block;width:calc(100% - 2px);max-width:16px;background:linear-gradient(90deg,rgba(255,255,255,.45),transparent 45%,rgba(0,0,0,.25)),var(--b);border-radius:5px 5px 0 0}
.ax{display:flex;justify-content:space-between;font-size:13px;color:var(--dim);margin-top:4px}
.shows .t{float:right;color:var(--ink)}
details{background:var(--key);box-shadow:var(--key-sh);border-radius:14px;margin-top:8px}summary{cursor:pointer;padding:9px 14px}summary .v{color:var(--dim)}details[open]{background:var(--card)}details ul{padding:0 14px 10px}details>:is(p,.keyc){padding:0 16px 14px}details li{padding:4px 0}details .v{color:var(--dim)}
.lead p:first-child{font-size:17px}h3{font:700 14px/1.4 var(--fb);color:var(--ink);margin:16px 0 0}
.in{padding:0 14px 12px}.in ul{padding:0;margin-top:8px}.in ul:not(.cols) li{padding:2px 0 2px 12px;text-indent:-12px}.in ul:not(.cols) li::before{content:'· ';color:var(--b)}
.src{font-size:13px;color:var(--dim)}.src a{color:inherit}.cols{columns:2;column-gap:16px}.cols li{break-inside:avoid}
.feature{display:block;margin-top:16px;border-radius:22px;padding:16px 18px;background:var(--gloss),var(--a);color:var(--on);box-shadow:var(--pri-sh)}.feature:hover{filter:brightness(1.06);text-decoration:none}
.feature small,.feature b,.feature span,.feature i{display:block}.feature small{font:700 12px/1.4 var(--fb);letter-spacing:.5px}.feature b{font:800 clamp(18px,5vw,23px)/1.25 var(--fd);margin:4px 0 6px}.feature i{font:700 17px/1 ui-monospace,Menlo,Consolas,monospace;margin-top:12px}
.ask{display:flex;align-items:center;gap:12px;background:var(--well);box-shadow:var(--well-sh);border-radius:18px;padding:12px 14px 12px 16px}.ask p{margin:0;flex:1}.ask button{padding:9px 14px;font-size:13px}
.story{font-size:16px}.tiles{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:16px}.tiles a{background:var(--key);box-shadow:var(--key-sh);border-radius:16px;padding:12px 15px}.tiles a:hover{filter:brightness(1.1);text-decoration:none}.tiles a:last-child:nth-child(odd){grid-column:1/-1}
.tiles b{display:block;font:700 15px/1.4 var(--fd);color:var(--ink)}.tiles span{font-size:13px;color:var(--dim)}
input[type=search]{width:100%;margin:16px 0 8px;border:0;border-radius:18px;background:var(--well);box-shadow:var(--well-sh);color:var(--ink);font:500 16px var(--fb);padding:13px 17px;appearance:none}input::placeholder{color:var(--dim);opacity:1}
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
/* Easy read: every colour goes quiet, the text gets bigger. One gray-black look, the same as on the homepage (the owner's choice; the cream paper one is gone). Logo and pictures stay. */
.machine{position:relative}.easy{position:absolute;top:24px;right:18px;padding:7px 12px;border-radius:14px;font:700 13px/1.4 var(--fb);background:var(--key);color:var(--ink);box-shadow:var(--key-sh)}
html.read{--bg:#1a1a1c;--txt:#d8d5ce;--ink:#efece5;--dim:#a8a59e;--a:#d8d5ce;--b:#d8d5ce;--c:#a9c6e0;--h2:#efece5;--on:#1a1a1c;--line:#3a3a3d;--well:#232326;--key:#2b2b2f;--card:#232326;--pop:#2b2b2f;--panel:none;--gloss:linear-gradient(transparent,transparent);--panel-sh:none;--well-sh:none;--key-sh:none;--pri-sh:none;--card-sh:none}
html.read body{font-size:18px;line-height:1.75}html.read body::before{display:none}
html.read :is(.doc,.story,.lead p:first-child){font-size:18px}html.read :is(.shows,.songs,.where,.meta,.in,details){font-size:17px}
html.read :is(h1,h2,h3,.brand,.play,button,.feature b,.tiles b){font-family:var(--fb)}
html.read h1{background:none;-webkit-text-fill-color:currentcolor;color:var(--ink);font-weight:700;font-size:clamp(26px,7vw,34px)}
html.read h2{font-size:21px;color:var(--h2);margin-top:34px}html.read h3{font-size:18px}
html.read .tiles a{line-height:1.4}html.read .brand{color:var(--ink)}html.read .bars b{background:var(--dim)}
html.read :is(.crumbs,.src,.foot,.ax,.facts span,.tiles span,.v){font-size:15px}html.read p{margin-top:16px}
html.read .feature{background:var(--card);color:var(--ink)}html.read .play{background:#ff6db5;color:#1a1a1c}
html.read .easy[aria-pressed=true]{background:var(--a);color:var(--on)}
@media(max-width:420px){.songs,.cols{columns:1}}"""

def forward(key, val):
    """Shared links are /show/DATE?play: apps preview this page, and a person goes straight on to the player."""
    v = json.dumps(val, ensure_ascii=False).replace('<', '\\u003c')
    return f"<script>{{const p=new URLSearchParams(location.search);if(p.has('play')){{p.delete('play');p.set('{key}',{v});location.replace('/?'+p)}}}}</script>\n"

def page(title, desc, path, body, ld=None, head=''):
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
<meta name="color-scheme" content="only dark">
<meta name="format-detection" content="telephone=no">
<meta name="darkreader-lock">
<link rel="icon" type="image/png" sizes="64x64" href="{ICON}">
<meta name="theme-color" content="#39FF14">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{LOGO}">
<meta property="og:site_name" content="DIAL·A·DEAD">
<meta name="twitter:card" content="summary">
{head}{lds}{HEAD}
</head>
<body>
<main class="machine">
<a class="brand" href="/"><img src="{BRAND}" alt="" width="36" height="36">DIAL·A·DEAD</a>{EASY}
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

def slug(n):
    return re.sub(r'[^a-z0-9]+', '-', n.lower().replace("'", '').replace('.', '').replace('&', 'and')).strip('-')

def gap(ds):
    p = [date.fromisoformat(d) for d in ds]
    return max(((b - a).days, a.isoformat(), b.isoformat()) for a, b in zip(p, p[1:]))

def ask(prompt):
    """A request to paste into an AI app. Names our address, so the app knows where to look."""
    return (f'<h2>ASK YOUR AI</h2><div class="ask"><p>{esc(prompt)}</p><button onclick="navigator.clipboard.writeText(this.previousElementSibling.textContent).then(()=>this.textContent=\'COPIED\')">COPY</button></div>'
            '<p class="src">Works once your AI is connected to <code>https://dialadead.com/mcp</code>. Free, no key. <a href="/agents">How to connect</a></p>')

def nights(n): return f'{n} night' + ('' if n == 1 else 's')

def song_page(n, ds, shows, longest, prev, nxt, story=('', ''), after=''):
    """Counts are of surviving tapes, and every sentence says so: the band played more nights than these."""
    by = defaultdict(list)
    for d in ds: by[d[:4]].append(d)
    top = max(by, key=lambda y: len(by[y])); days, a, b = gap(ds)
    lead = (f'The Grateful Dead played {n} on {nights(len(ds))} that survive on tape, from '
            f'{long_date(ds[0])} to {long_date(ds[-1])}.')
    if len(ds) > 9: lead += f' The most on tape from one year is {len(by[top])}, in {top}.'
    if days > 730: lead += f' The longest gap between tapes is {days / 365.25:.1f} years, from {long_date(a)} to {long_date(b)}.'
    title = f'{n} by the Grateful Dead: every version on tape | DIAL·A·DEAD'
    desc = (f'{n}: {nights(len(ds))} on tape, first {long_date(ds[0])}, last {long_date(ds[-1])}. '
            'See every date and the longest versions, and stream them free.')
    m = max(map(len, by.values()))
    bars = ''.join(f'<i title="{y}: {len(by.get(str(y), []))}"><b style="height:{len(by.get(str(y), [])) / m * 100:.0f}%"></b></i>'
                   for y in range(1965, 1996))
    v = lambda d: f' <span class="v">— {esc(where(shows[d]))}</span>' if where(shows[d]) else ''
    link = lambda d: f'<a href="/show/{d}">{esc(long_date(d))}</a>'
    body = [f'<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › <a href="/songs">Songs</a> › {esc(n)}</div>',
            f'<h1>{esc(n)}</h1>', f'<p>{esc(lead)}</p>',
            f'<div class="facts"><div><b>{len(ds)}</b><span>nights on tape</span></div>'
            f'<div><b><a href="/show/{ds[0]}">{esc(short_date(ds[0]))}</a></b><span>first on tape</span></div>'
            f'<div><b><a href="/show/{ds[-1]}">{esc(short_date(ds[-1]))}</a></b><span>last on tape</span></div></div>',
            f'<a class="play" href="/?song={quote_plus(n)}">▶ PLAY EVERY VERSION</a>',
            f'<h2>NIGHTS ON TAPE, BY YEAR</h2><div class="bars" role="img" aria-label="Nights on tape by year. The full list is below.">{bars}</div>'
            '<div class="ax"><span>1965</span><span>1975</span><span>1985</span><span>1995</span></div>']
    import shape_pages as SH
    if n in SH.SONGS: body.append(f'<a class="feature" href="/shape/{slug(n)}"><small>NEW · SEE THE MUSIC</small><b>The Shape of {esc(n)}</b><span>{SH.SONGS[n]["card"]}</span></a>')
    body.append(story[0])
    top5 = [x for x in longest if x[0] in shows][:5]
    if len(top5) > 1:
        body.append('<h2>LONGEST VERSIONS ON TAPE</h2><ul class="shows">' + ''.join(
            f'<li><span class="t">{s // 60}:{s % 60:02d}{"*" if jam else ""}</span>{link(d)}{v(d)}</li>' for d, s, *jam in top5) + '</ul>'
            + '<p>Quiet tuning before and after the song is left out, so the track itself can run longer.</p>'
            + ('<p>* Probably includes the jam that followed: the tape keeps both on one track.</p>' if any(len(x) > 2 for x in top5) else ''))
    body.append(after)
    body.append(f'<h2>EVERY NIGHT ({len(ds)})</h2>' + ''.join(
        f'<details{" open" if len(ds) < 13 else ""}><summary>{y} <span class="v">· {nights(len(x))}</span></summary><ul>'
        + ''.join(f'<li>{link(d)}{v(d)}</li>' for d in x) + '</ul></details>' for y, x in sorted(by.items())))
    body.append(story[1])
    body.append(ask(f'Use Dial-A-Dead to tell me the story of {n} by the Grateful Dead, then play one version from each era.'))
    body.append('<p>Counted from one recording of each night on Archive.org. The band played more shows than survive on tape, '
                'and tape labels can be wrong. <!--email_off--><a href="mailto:hello@neondeadhead.com?subject='
                + quote_plus(f'Fix: {n}').replace('+', '%20') + '">Report a mistake</a><!--/email_off--> · <a href="/data">All the data</a></p>')
    body.append(f'<div class="nav"><a href="/song/{slug(prev)}">← {esc(prev)}</a><a href="/song/{slug(nxt)}">{esc(nxt)} →</a></div>')
    url = f'{SITE}/song/{slug(n)}'
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', 'name': title, 'url': url, 'description': lead,
         'about': {'@type': 'MusicComposition', 'name': n},
         'publisher': {'@type': 'Organization', 'name': 'NeonDeadhead', 'url': 'https://neondeadhead.com'}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Songs', 'item': f'{SITE}/songs'},
            {'@type': 'ListItem', 'position': 2, 'name': n, 'item': url}]}]}
    return page(title, desc, f'/song/{slug(n)}', '\n'.join(body), ld, forward('song', n))

def songs_page(songs):
    top = sorted((n for n in songs if n not in ('Drums', 'Space')), key=lambda n: -len(songs[n]))[:10]
    li = lambda n: f'<li><a href="/song/{slug(n)}">{esc(n)}</a> <span class="v">{len(songs[n])}</span></li>'
    body = ('<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › Songs</div><h1>Every Grateful Dead song on tape</h1>'
            f'<p>{len(songs)} songs, with the number of nights each one survives on tape. Pick one for every date, its longest versions and a play-all button.</p>'
            f'<h2>MOST NIGHTS ON TAPE</h2><ul class="songs">{"".join(map(li, top))}</ul>'
            f'<h2>ALL SONGS, A–Z</h2><ul class="songs">{"".join(map(li, sorted(songs, key=sort_key)))}</ul>')
    return page(f'All {len(songs)} Grateful Dead songs on tape, A–Z | DIAL·A·DEAD',
                f'Every song the Grateful Dead left on tape from 1965 to 1995: {len(songs)} songs, how many nights each survives, and links to hear them all.', '/songs', body)

def sort_key(n): return re.sub(r'^(the|a) |[^a-z0-9 ]', '', n.lower())

def show_page(k, s, prev, nxt, songs, room='', extra='', sets=(), known=()):
    import setlist_pages as SL
    y = k[:4]; ld_date = long_date(k); w = where(s)
    rec = {'aud': 'Audience', 'mix': 'Soundboard + audience'}.get(s.get('type'), 'Soundboard'); part = s.get('partial')
    title = show_title(k, w, sets)
    desc = (f'Stream the Grateful Dead concert from {ld_date}' + (f' at {w}' if w else '')
            + f'. {rec} recording, free from Archive.org' + (f' — {len(songs)} songs incl. '
            + ', '.join(songs[:3]) if songs else '') + '.')
    if sets: desc = (f'What the Grateful Dead played on {ld_date}' + (f' at {w}' if w else '') + f': {SL.line(sets)}. '
                     f'The setlist in order, and the {rec.lower()} recording to play free.')
    body = [f'<div class="crumbs"><a href="/">Home</a> › <a href="/shows">Shows</a> › <a href="/year/{y}">{y}</a> › {esc(ld_date)}</div>',
            show_h1(k)]
    if w: body.append(f'<div class="where">{f'<a href="{room}">{esc(w)}</a>' if room else esc(w)}</div>')
    body.append(f'<div class="meta">{"" if concert(k, s) else "Not a concert: studio, rehearsal or odds and ends · "}{rec} recording{"" if not part else f" · Set {part[3:]} only" if part[:3] == "set" else " · Part of the night is missing from the tape"} · Archive.org</div>')
    body.append(f'<a class="play" href="/?date={k}">▶ PLAY THIS SHOW</a>')
    import build_orbs; body.append(build_orbs.html(k, num_date(k)))
    if sets: body.append(SL.section(sets, known, songs))
    elif songs:
        body.append(f'<h2>SONGS PLAYED · A–Z ({len(songs)})</h2><ul class="songs">'
                    + ''.join(f'<li><a href="/song/{slug(x)}">{esc(x)}</a></li>' for x in songs) + '</ul>')
    if k in REMEMBERS: body.append(f'<a class="feature" href="/remembers#{k}"><small>EYES OF THE WORLD</small><b>The song remembers this night</b><span>Its whole life with the band, told by the song.</span></a>')
    if extra: body.append(extra)
    body.append(ask(f'Use Dial-A-Dead to tell me about the Grateful Dead show on {ld_date}, then play it.'))
    body.append(f'<p>Every recording Archive.org holds for this night — soundboards, matrixes and '
                f'audience tapes — is selectable in the player. Source: '
                f'<a href="https://archive.org/details/{esc(s["id"])}">{esc(s["id"])}</a>.</p>')
    body.append(f'<p><a href="/embed?date={k}">Add this show to your site or your agent</a></p>')
    body.append('<div class="nav">'
                + (f'<a href="/show/{prev}">← {esc(long_date(prev))}</a>' if prev else '<span></span>')
                + (f'<a href="/show/{nxt}">{esc(long_date(nxt))} →</a>' if nxt else '<span></span>') + '</div>')
    ld = {'@context': 'https://schema.org', '@type': 'MusicEvent',
          'name': f'Grateful Dead — {ld_date}', 'alternateName': f'Grateful Dead {num_date(k)}', 'startDate': k, 'endDate': k,
          'description': desc, 'image': LOGO,
          'eventStatus': 'https://schema.org/EventScheduled',
          'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
          'performer': {'@type': 'MusicGroup', 'name': 'Grateful Dead'},
          'location': {'@type': 'Place', 'name': real(s.get('venue')) or 'Unknown venue',
                       'address': real(s.get('city')) or 'Unknown'},
          'url': f'{SITE}/show/{k}'}
    if sets: ld['workPerformed'] = SL.ld_songs(sets)
    return page(title, desc, f'/show/{k}', '\n'.join(body), ld, forward('date', k)
                + f'<link rel="alternate" type="application/json+oembed" title="{esc(title)}" href="{SITE}/api/oembed?url={SITE.replace(":", "%3A").replace("/", "%2F")}%2Fshow%2F{k}">\n')

REMEMBERS = set()     # nights with a memory on /remembers, filled by main()

def year_page(y, keys, shows, years, extra=''):
    i = years.index(y); prev = years[i-1] if i else None; nxt = years[i+1] if i+1 < len(years) else None
    title = f'Grateful Dead {y} Shows — Stream All {len(keys)} Concerts | DIAL·A·DEAD'
    desc = (f'All {len(keys)} Grateful Dead concerts from {y}, free to stream from Archive.org: '
            f'{", ".join(long_date(k) for k in keys[:3])} and more.')
    import build_orbs
    items = build_orbs.DOT_CSS + ''.join(f'<li>{build_orbs.dot(k)}<a href="/show/{k}">{esc(long_date(k))}</a>'
                    + (f' <span class="v">— {esc(where(shows[k]))}</span>' if where(shows[k]) else '')
                    + '</li>' for k in keys)
    body = (f'<div class="crumbs"><a href="/">Home</a> › <a href="/shows">Shows</a> › {y}</div>'
            f'<h1>Grateful Dead {y} Shows</h1>'
            f'<div class="meta">{len(keys)} shows · tap one to read about it and stream it</div>'
            f'<p>Each show has its own orb. Its five colors are five numbers from that night, so no two are alike.</p><ul class="shows">{items}</ul>'
            + extra + '<div class="nav">'
            + (f'<a href="/year/{prev}">← {prev}</a>' if prev else '<span></span>')
            + (f'<a href="/year/{nxt}">{nxt} →</a>' if nxt else '<span></span>') + '</div>'
            f'<h2>ALL YEARS</h2>{year_links(years, y)}')
    return page(title, desc, f'/year/{y}', body)

def main():
    shows = json.load(open('shows.json')); keys = sorted(shows); songs = songs_by_date()
    import build_orbs; build_orbs.write()
    if os.path.exists('remembers.json'): REMEMBERS.update(v['date'] for v in json.load(open('remembers.json', encoding='utf-8'))['nights'])
    from build_hotline import add as hotline; hotline()
    from build_cornell import add as cornell; cornell()
    from build_connections import Connections
    by_year = defaultdict(list)
    for k in keys: by_year[k[:4]].append(k)
    years = sorted(by_year)
    with open('pages.css', 'w', encoding='utf-8') as f: f.write(theme() + '\n' + CSS + '\n')
    by_song = defaultdict(list)
    for d, ns in sorted(songs.items()):
        if d in shows:
            for n in ns: by_song[n].append(d)
    conn = Connections(shows, by_song, slug, where)
    room = lambda k: (lambda r: f'/venue/{r}' if r and len(conn.rooms[r]['dates']) > 1 else '')(conn.room_of.get(k))
    for d in ('show', 'year', 'song', 'connections', 'venue'):
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    import setlist_pages as SL
    sets = SL.load(); silent = [k for k in sets if k not in shows and SL.listed(sets[k])]; pages = sorted(keys + silent)
    lost = defaultdict(list)
    for k in sorted(sets):
        if k not in shows: lost[k[:4]].append((k, sets[k]))
    for i, k in enumerate(pages):
        near = (pages[i-1] if i else None, pages[i+1] if i+1 < len(pages) else None); sl = SL.listed(sets.get(k, []))
        with open(f'show/{k}.html', 'w') as f:
            if k in shows: f.write(show_page(k, shows[k], *near, songs.get(k, []), room(k), conn.show_extra(k), sl, by_song))
            else: f.write(SL.untaped(k, sl, *near, min(keys, key=lambda d: abs((date.fromisoformat(d) - date.fromisoformat(k)).days)), by_song))
    with open('shows.html', 'w') as f: f.write(SL.shows_page(by_year, sets, lost, shows))
    for y in years:
        with open(f'year/{y}.html', 'w') as f: f.write(year_page(y, by_year[y], shows, years, SL.year_extra(lost.get(y), y) + conn.year_extra(y)))
    follows = SL.follows(sets)
    names = sorted(by_song, key=sort_key); longest = json.load(open('longest.json'))
    assert len({slug(n) for n in names}) == len(names), 'two songs share a page name'
    for i, n in enumerate(names):
        with open(f'song/{slug(n)}.html', 'w') as f:
            f.write(song_page(n, by_song[n], shows, longest.get(n, []), names[i-1], names[(i+1) % len(names)], conn.song_story(n), SL.after(n, follows, by_song)))
    with open('songs.html', 'w') as f: f.write(songs_page(by_song))
    for i in conn.topics:
        with open(f'connections/{i}.html', 'w') as f: f.write(conn.topic_page(page, i, SITE))
    venues, own = conn.venues_page(page)
    for k in own:
        with open(f'venue/{k}.html', 'w') as f: f.write(conn.venue_page(page, k, SITE))
    for name, text in (('venues', venues), ('connections', conn.home_page(page)), ('connections/essays', conn.essays_page(page))):
        with open(f'{name}.html', 'w') as f: f.write(text)
    ix = json.load(open('history/index.json'))                  # so the MCP tool can name the page
    for e in ix:
        e.pop('p', None)
        if e['id'] in conn.path: e['p'] = conn.path[e['id']]
    with open('history/index.json', 'w') as f: json.dump(ix, f, ensure_ascii=False, separators=(',', ':'))
    conn.write_data(set(own))
    with open('connections/find.json', 'w') as f: json.dump(conn.find(), f, ensure_ascii=False, separators=(',', ':'))
    from build_today import main as today; today(shows, songs, longest, where)
    import build_resources as res
    with open('agentic-resources.html', 'w') as f: f.write(res.html(page, SITE, esc))
    import build_ai as ai
    with open('grateful-dead-ai.html', 'w') as f: f.write(ai.html(page, SITE, esc))
    import build_hey as hey, shape_pages, build_remembers; build_remembers.build(page, SITE, esc, long_date, slug)
    with open('hey.html', 'w') as f: f.write(hey.html(page, SITE, esc, long_date, where, shape_pages))
    import shape_pages as SH
    for n in SH.SONGS:
        with open(f'shape/{slug(n)}.html', 'w') as f: f.write(SH.html(n, page, SITE, esc, slug, long_date, where))
    import build_embed as em
    with open('embed.html', 'w') as f: f.write(em.html(page, SITE, esc))
    with open('player.html', 'w') as f: f.write(em.player())
    from build_agents import main as agents; agents()
    urls = ['/', '/shows', '/agents', '/hey', '/remembers', '/embed', *(f'/shape/{slug(n)}' for n in SH.SONGS), '/agentic-resources', '/grateful-dead-ai', '/data', '/connections', '/connections/essays', '/songs', '/venues'] + [f'/connections/{i}' for i in conn.topics] + [f'/venue/{k}' for k in own] + [f'/year/{y}' for y in years] + [f'/song/{slug(n)}' for n in names] + [f'/show/{k}' for k in pages]
    with open('sitemap.xml', 'w') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + ''.join(f'  <url><loc>{SITE}{u}</loc></url>\n' for u in urls) + '</urlset>\n')
    from build_markdown import main as md; md()
    print(f'wrote {len(keys)} show pages, {len(silent)} setlist-only pages, {len(years)} year pages, {len(names)} song pages, {len(conn.topics)} connection pages, {len(own)} venue pages, sitemap with {len(urls)} URLs')

if __name__ == '__main__':
    main()
