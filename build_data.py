#!/usr/bin/env python3
"""Regenerates data.html (/data) and datasets/ from shows.json + songs.json. No network.

  python3 build_data.py    # after any change to shows.json, songs.json or history/

The page shows only facts computed from our own index. It counts nights that survive
on tape, so it never says how often the band really played something.
"""
import csv, html, json, os, urllib.parse
from collections import Counter
from datetime import date
from build_pages import BRAND, EASY, HEAD, slug

SITE = 'https://dialadead.com'
shows = json.load(open('shows.json')); raw = json.load(open('songs.json')); D = raw['d']
songs = {k: sorted(D[int(x, 36)] for x in v.split(',')) for k, v in raw['s'].items()}
arts = sum('own' not in e for e in json.load(open('history/index.json'))); essays = len(json.load(open('history/links.json')))
perf = sum(map(len, songs.values()))
E = html.escape
nice = lambda k: f'{date.fromisoformat(k):%b} {int(k[8:])}, {k[:4]}'

def gap(ds):
    p = [date.fromisoformat(x) for x in ds]
    return max((((b - a).days, a.isoformat(), b.isoformat()) for a, b in zip(p, p[1:])), default=(0, '', ''))

os.makedirs('datasets', exist_ok=True)
def out(name, head, rows):
    with open(f'datasets/{name}', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(head); w.writerows(rows)
    return os.path.getsize(f'datasets/{name}')
KIND = {'sbd': 'soundboard', 'mtx': 'matrix', 'aud': 'audience'}
sizes = {
  'shows.csv': out('shows.csv', ['date', 'venue', 'city', 'recording_type', 'archive_org_id', 'play_url'],
      [[k, s['venue'], s['city'], KIND.get(s['type'], s['type']), s['id'], f'{SITE}/?date={k}'] for k, s in sorted(shows.items())]),
  'songs.csv': out('songs.csv', ['song', 'shows_on_tape', 'first_on_tape', 'last_on_tape', 'longest_gap_days', 'gap_from', 'gap_to'],
      [[k, len(v), v[0], v[-1], *gap(v)] for k, v in sorted(songs.items())]),
  'performances.csv': out('performances.csv', ['date', 'song'], sorted((d, k) for k, v in songs.items() for d in v))}

longest = json.load(open('longest.json'))   # build_lengths.py
sizes['longest_versions.csv'] = out('longest_versions.csv', ['song', 'rank', 'date', 'seconds', 'venue', 'city'],
      [[k, i + 1, d, s, shows[d]['venue'], shows[d]['city']] for k, v in longest.items() for i, (d, s) in enumerate(v) if d in shows])
clock = lambda s: f'{s // 60}:{s % 60:02d}'
def mix(k):   # link format: parseMix() in index.html
    return '/?mix=' + '~'.join(f'{d}:{urllib.parse.quote_plus(k)}' for d, _ in longest[k]) + '&name=' + urllib.parse.quote_plus('Longest ' + k)

SETS = [('shows.csv', 'Shows', f'{len(shows):,} concerts: date, venue, city, recording type, Archive.org ID and play link', 'text/csv'),
        ('songs.csv', 'Songs', f'{len(songs):,} songs: shows on tape, first and last date, longest gap', 'text/csv'),
        ('longest_versions.csv', 'Longest versions', f'Up to 10 longest tracks for each of {len(longest)} songs', 'text/csv'),
        ('performances.csv', 'Performances', f'{perf:,} rows: every song on every indexed night', 'text/csv')]
LICENSE = 'https://creativecommons.org/licenses/by/4.0/'   # ours to give: dates, counts, rankings. Not the music, the Wikipedia text or the essays.
CITE = f'Dial-A-Dead (NeonDeadhead). “Dead Data: Grateful Dead shows and songs on tape, {min(shows)[:4]}–{max(shows)[:4]}.” dialadead.com/data.'
ld = {'@context': 'https://schema.org', '@type': 'DataCatalog', 'name': 'Dead Data', 'url': f'{SITE}/data', 'license': LICENSE,
      'description': 'Open data about Grateful Dead concerts and songs, 1965-1995, compiled from recordings on Archive.org.',
      'publisher': {'@type': 'Organization', 'name': 'NeonDeadhead', 'url': 'https://neondeadhead.com'},
      'dataset': [{'@type': 'Dataset', 'name': f'Grateful Dead {n.lower()} on tape, 1965-1995', 'description': f'{d}. Compiled by Dial-A-Dead from Archive.org recordings; covers nights that survive on tape, not every concert played.',
                   'url': f'{SITE}/data', 'isAccessibleForFree': True, 'temporalCoverage': f'{min(shows)}/{max(shows)}', 'creator': {'@type': 'Organization', 'name': 'Dial-A-Dead', 'url': SITE},
                   'isBasedOn': 'https://archive.org/details/GratefulDead', 'license': LICENSE, 'creditText': 'Dial-A-Dead, https://dialadead.com/data', 'keywords': ['Grateful Dead', 'concerts', 'setlists', 'live music'],
                   'distribution': [{'@type': 'DataDownload', 'encodingFormat': m, 'contentUrl': f'{SITE}/datasets/{f}'}]} for f, n, d, m in SETS]}

yr = Counter(k[:4] for k in shows); mx = max(yr.values())
def cols(c, unit):
    m = max(c.values()) or 1
    return ''.join(f'<i tabindex="0" role="img" aria-label="{y}: {c.get(str(y), 0)} {unit}" data-y="{y}" data-n="{c.get(str(y), 0)}"><b style="height:{c.get(str(y), 0) / m * 100:.1f}%"></b></i>' for y in range(1965, 1996))
AX = '<div class="ax"><span>1965</span><span>1975</span><span>1985</span><span>1995</span></div>'
table = lambda c, h: f'<details><summary>See the numbers</summary><table><tr><th>Year</th><th>{h}</th></tr>' + ''.join(f'<tr><td>{y}</td><td>{c.get(str(y), 0)}</td></tr>' for y in range(1965, 1996)) + '</table></details>'
# Check a surprising new entry here against the tape; fix it in build_songs.py (not_theirs, ADD).
back = sorted(((gap(v), k) for k, v in songs.items() if len(v) >= 40), reverse=True)[:6]
star = songs['Dark Star']
size = lambda b: f'{b / 1e6:.1f} MB' if b > 1e6 else f'{b // 1000} KB'

page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dead Data: 30 years of Grateful Dead songs and shows, counted</title>
<meta name="description" content="See when the Grateful Dead played any of {len(songs)} songs, year by year, from {len(shows):,} nights on tape. Free downloads of every show, song and performance.">
<link rel="canonical" href="{SITE}/data">
<meta property="og:title" content="Dead Data: 30 years of the Grateful Dead, counted">
<meta property="og:description" content="Pick a song and see the years it lived, vanished and came back.">
<meta property="og:image" content="{SITE}/Skull.png">
<meta property="og:url" content="{SITE}/data">
<meta name="theme-color" content="#39FF14">
<meta name="color-scheme" content="only dark">
<meta name="darkreader-lock">
<link rel="icon" href="/favicon.ico">
<script type="application/ld+json">{json.dumps(ld, separators=(',', ':'))}</script>
{HEAD}
<style>
.dim,.ax,label,summary,th,td span,.facts span{{color:var(--dim)}} .dim,label,summary{{font-size:14px}} [hidden]{{display:none}}
label{{display:block;margin:20px 0 6px 4px}} td span{{font-size:14px;display:block}}
input{{font:700 20px/1.3 var(--fb);color:var(--a);background:var(--well);border:0;border-radius:18px;box-shadow:var(--well-sh);padding:13px 18px;width:100%}}
.facts{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:20px 0 6px}}
.facts b{{display:block;color:var(--ink);font-size:clamp(17px,4.6vw,24px);line-height:1.25}} .facts span{{font-size:13px}}
.plot{{position:relative;margin-top:40px}}
.bars{{display:flex;height:170px;border-bottom:1px solid var(--line)}}
.bars i{{flex:1;display:flex;align-items:flex-end;justify-content:center;cursor:default}}
.bars b{{display:block;width:calc(100% - 2px);max-width:20px;background:linear-gradient(90deg,rgba(255,255,255,.45),transparent 45%,rgba(0,0,0,.25)),var(--b);border-radius:6px 6px 0 0}}
.bars i:hover b,.bars i:focus b{{background-color:var(--a)}}
.ax{{display:flex;justify-content:space-between;font-size:13px;margin:4px 0 8px}}
.tip{{position:absolute;top:-34px;transform:translateX(-50%);background:var(--pop);box-shadow:var(--key-sh);border-radius:12px;padding:4px 12px;font-size:13px;white-space:nowrap;pointer-events:none;display:none}}
summary{{cursor:pointer;width:max-content}}
table{{border-collapse:collapse;width:100%;margin:10px 0 12px}} th{{text-align:left;font-size:13px;font-weight:500}}
td,th{{padding:9px 10px 9px 0;border-bottom:1px solid var(--line);vertical-align:top}} td:last-child,th:last-child{{text-align:right;padding-right:0;white-space:nowrap}}
details table{{width:200px}}
</style>
</head>
<body>
<main class="machine doc">
<a class="brand" href="/"><img src="{BRAND}" alt="" width="36" height="36">DIAL·A·DEAD</a>{EASY}
<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › Data Products</div>
<h1>Every song had a life. Look one up.</h1>
<p>Pick a song to see the years it was played, when it vanished and when it came back. Counted from {len(shows):,} nights on tape.</p>

<label for="q">Song</label>
<input id="q" list="all" value="Dark Star" autocomplete="off" spellcheck="false">
<datalist id="all">{''.join(f'<option value="{E(k)}">' for k in sorted(songs))}</datalist>
<div class="facts" id="f"><div><b>{len(star)}</b><span>nights on tape</span></div><div><b>{nice(star[0])}</b><span>first on tape</span></div><div><b>{nice(star[-1])}</b><span>last on tape</span></div></div>
<div class="plot" id="p1"><div class="bars">{cols(Counter(d[:4] for d in star), 'nights')}</div>{AX}<div class="tip"></div></div>
<p id="n" class="dim">Longest gap between tapes: {nice(gap(star)[1])} to {nice(gap(star)[2])}.</p>
<p><a id="go" href="/?date={star[-1]}">Play its last night, {nice(star[-1])}</a><br><a id="ev" href="/?song=Dark+Star">Play all {len(star)} in order</a><br><a id="sp" href="/song/dark-star">See every date</a></p>
<div id="t">{table(Counter(d[:4] for d in star), 'Nights')}</div>

<div id="lg"><h2>Longest versions</h2>
<p><a id="lm" href="{E(mix('Dark Star'))}">Play them in a row</a></p>
<table id="lt"><tr><th>Night</th><th>Length</th></tr>
{''.join(f'<tr><td><a href="/?date={d}">{nice(d)}</a></td><td>{clock(s)}</td></tr>' for d, s in longest['Dark Star'][:5])}
</table></div>

<h2>Gone for years, then back</h2>
<p>The longest gaps between two nights on tape, for songs found on 40 or more.</p>
<table><tr><th>Song</th><th>Away</th></tr>
{''.join(f'<tr><td><a href="/song/{slug(k)}">{E(k)}</a><span><a href="/?date={a}">{nice(a)}</a> to <a href="/?date={b}">{nice(b)}</a></span></td><td>{n / 365.25:.1f} years</td></tr>' for (n, a, b), k in back)}
</table>

<h2>Nights on tape, by year</h2>
<div class="plot" id="p2"><div class="bars">{cols(yr, 'nights')}</div>{AX}<div class="tip"></div></div>
{table(yr, 'Nights')}

<h2>Take the data</h2>
<table><tr><th>File</th><th>Size</th></tr>
{''.join(f'<tr><td><a href="/datasets/{f}" download>{f}</a><span>{d}</span></td><td>{size(sizes[f])}</td></tr>' for f, n, d, m in SETS)}
</table>
<h2>Use it, cite it</h2>
<p>These files are free for anything, from a school paper to a book or an app, under <a href="{LICENSE}">CC BY 4.0</a>. All we ask is credit with a link. This works:</p>
<div class="ask"><p>{CITE}</p><button onclick="navigator.clipboard.writeText(this.previousElementSibling.textContent+' Accessed '+new Date().toLocaleDateString('en-US',{{year:'numeric',month:'long',day:'numeric'}})+'.').then(()=>this.textContent='COPIED')">COPY</button></div>
<p class="dim" style="margin-top:14px">The license covers our dates, counts and rankings. The music, the Wikipedia articles and the essays belong to others and keep their own terms. Found a mistake? <!--email_off--><a href="mailto:hello@neondeadhead.com?subject=Dead%20Data">Tell us</a><!--/email_off--> and we'll check it against the tape.</p>
<p>AI assistants can also ask about the band's history: {arts} Wikipedia articles and {essays} fan essays, through the <a href="/agents">Dial-A-Dead connector</a> or <a href="/api/history?q=Wall%20of%20Sound">/api/history</a>. The full list of what's open is in <a href="/openapi.json">openapi.json</a>.</p>
<p class="dim">These counts come from one recording per night on <a href="https://archive.org/details/GratefulDead">Archive.org</a>. Shows nobody taped are missing, and some old tape labels are wrong, so treat them as a very good guide rather than the official record.</p>
</main>
<script>
const $=s=>document.querySelector(s), fmt=k=>new Date(k+'T12:00Z').toLocaleDateString('en-US',{{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'}});
let db, lens;
const tip=p=>{{const t=p.querySelector('.tip'),show=e=>{{const i=e.target.closest('i');if(!i) return;
  t.innerHTML=`<b>${{+i.dataset.n}}</b> ${{+i.dataset.n===1?'night':'nights'}} in ${{+i.dataset.y}}`;t.style.display='block';
  const w=t.offsetWidth/2,x=i.offsetLeft+i.offsetWidth/2;t.style.left=Math.min(p.offsetWidth-w,Math.max(w,x))+'px';}},hide=()=>t.style.display='none';
  p.addEventListener('pointerover',show);p.addEventListener('focusin',show);p.addEventListener('pointerleave',hide);p.addEventListener('focusout',hide);}};
tip($('#p1'));tip($('#p2'));
async function pick(){{
  const v=$('#q').value.trim().toLowerCase(); if(!v) return;
  db||=fetch('/songs.json').then(r=>r.json()).catch(e=>{{db=null;throw e;}});
  let j;try{{j=await db;}}catch(e){{$('#n').textContent='The song list did not load. Try again.';return;}}
  const k=Object.keys(j.s).find(s=>s.toLowerCase()===v); if(!k) return;
  const ds=j.s[k].split(',').map(x=>j.d[parseInt(x,36)]).sort(), c={{}};ds.forEach(d=>c[d.slice(0,4)]=(c[d.slice(0,4)]||0)+1);
  const m=Math.max(...Object.values(c));
  $('#p1').querySelectorAll('i').forEach(i=>{{const n=c[i.dataset.y]||0;i.dataset.n=n;i.setAttribute('aria-label',`${{i.dataset.y}}: ${{n}} nights`);i.firstChild.style.height=n/m*100+'%';}});
  const F=$('#f').querySelectorAll('b');F[0].textContent=ds.length;F[1].textContent=fmt(ds[0]);F[2].textContent=fmt(ds.at(-1));
  let g=0,a='',b='';ds.forEach((d,i)=>{{const n=i?new Date(d)-new Date(ds[i-1]):0;if(n>g){{g=n;a=ds[i-1];b=d;}}}});
  $('#n').textContent=a?`Longest gap between tapes: ${{fmt(a)}} to ${{fmt(b)}}.`:'';
  $('#go').href='/?date='+ds.at(-1);$('#go').textContent='Play its last night, '+fmt(ds.at(-1));
  $('#ev').href='/?song='+encodeURIComponent(k);$('#ev').textContent=`Play all ${{ds.length}} in order`;
  $('#sp').href='/song/'+k.toLowerCase().replace(/['.]/g,'').replace(/&/g,'and').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
  $('#t').querySelectorAll('tr').forEach(r=>{{const y=r.cells[0].textContent;if(+y) r.cells[1].textContent=c[y]||0;}});
  lens||=fetch('/longest.json').then(r=>r.json()).catch(()=>{{lens=null;return {{}};}});
  const L=(await lens)[k]; if($('#q').value.trim().toLowerCase()!==v) return;
  $('#lg').hidden=!L; if(!L) return;
  $('#lm').href='/?mix='+L.map(([d])=>d+':'+encodeURIComponent(k)).join('~')+'&name='+encodeURIComponent('Longest '+k);
  const T=$('#lt');while(T.rows.length>1) T.deleteRow(1);
  for(const [d,s] of L.slice(0,5)){{const r=T.insertRow(),a=document.createElement('a');a.href='/?date='+d;a.textContent=fmt(d);r.insertCell().append(a);r.insertCell().textContent=Math.floor(s/60)+':'+String(s%60).padStart(2,'0');}}
}}
$('#q').addEventListener('input',pick);$('#q').addEventListener('focus',e=>e.target.select());
</script>
</body>
</html>
'''
open('data.html', 'w').write(page)
open('datasets/LICENSE.txt', 'w').write(f'''The CSV files in this folder are by Dial-A-Dead (NeonDeadhead), under Creative Commons Attribution 4.0 International.
{LICENSE}

Use them for anything. Please credit: {CITE}

They were compiled from the tape listings in the Grateful Dead collection at Archive.org and count nights that
survive on tape, not every concert played. The license does not cover the recordings themselves.
''')
print(f'{len(shows)} shows, {len(songs)} songs, {perf} performances', sizes, [(k, g) for g, k in back])
from build_markdown import main as md; md()
