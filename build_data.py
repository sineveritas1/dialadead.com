#!/usr/bin/env python3
"""Regenerates data.html (/data) and datasets/ from shows.json + songs.json. No network.

  python3 build_data.py    # after any change to shows.json, songs.json or history/

The page shows only facts computed from our own index. It counts nights that survive
on tape, so it never says how often the band really played something.
"""
import csv, html, json, os, urllib.parse
from collections import Counter
from datetime import date

SITE = 'https://dialadead.com'
shows = json.load(open('shows.json')); raw = json.load(open('songs.json')); D = raw['d']
songs = {k: sorted(D[int(x, 36)] for x in v.split(',')) for k, v in raw['s'].items()}
arts = len(json.load(open('history/index.json'))); essays = len(json.load(open('history/links.json')))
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
ld = {'@context': 'https://schema.org', '@type': 'DataCatalog', 'name': 'Dead Data', 'url': f'{SITE}/data',
      'description': 'Open data about Grateful Dead concerts and songs, 1965-1995, compiled from recordings on Archive.org.',
      'publisher': {'@type': 'Organization', 'name': 'Dial-A-Dead', 'url': SITE},
      'dataset': [{'@type': 'Dataset', 'name': f'Grateful Dead {n.lower()} on tape, 1965-1995', 'description': f'{d}. Compiled by Dial-A-Dead from Archive.org recordings; covers nights that survive on tape, not every concert played.',
                   'url': f'{SITE}/data', 'isAccessibleForFree': True, 'temporalCoverage': f'{min(shows)}/{max(shows)}', 'creator': {'@type': 'Organization', 'name': 'Dial-A-Dead', 'url': SITE},
                   'isBasedOn': 'https://archive.org/details/GratefulDead', 'keywords': ['Grateful Dead', 'concerts', 'setlists', 'live music'],
                   'distribution': [{'@type': 'DataDownload', 'encodingFormat': m, 'contentUrl': f'{SITE}/datasets/{f}'}]} for f, n, d, m in SETS]}

yr = Counter(k[:4] for k in shows); mx = max(yr.values())
def cols(c, unit):
    m = max(c.values()) or 1
    return ''.join(f'<i tabindex="0" role="img" aria-label="{y}: {c.get(str(y), 0)} {unit}" data-y="{y}" data-n="{c.get(str(y), 0)}"><b style="height:{c.get(str(y), 0) / m * 100:.1f}%"></b></i>' for y in range(1965, 1996))
AX = '<div class="ax"><span>1965</span><span>1975</span><span>1985</span><span>1995</span></div>'
table = lambda c, h: f'<details><summary>See the numbers</summary><table><tr><th>Year</th><th>{h}</th></tr>' + ''.join(f'<tr><td>{y}</td><td>{c.get(str(y), 0)}</td></tr>' for y in range(1965, 1996)) + '</table></details>'
# Wrong in songs.json, checked against the tapes: The Weight on 1971-04-29 is the opening
# band's set, and The Same Thing on 1971-12-31 is missing. Check any new entry the same way.
NOT_REAL = {'The Weight', 'The Same Thing'}
back = sorted(((gap(v), k) for k, v in songs.items() if len(v) >= 40 and k not in NOT_REAL), reverse=True)[:6]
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
<link rel="icon" href="/favicon.ico">
<script type="application/ld+json">{json.dumps(ld, separators=(',', ':'))}</script>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:#050505;color:#ddd;font:16px/1.6 ui-monospace,Menlo,Consolas,monospace;padding:32px 20px 60px}}
main{{max-width:720px;margin:auto}}
h1{{color:#39FF14;font-size:clamp(26px,6vw,38px);line-height:1.2;text-wrap:balance;margin:18px 0 12px;text-shadow:0 0 14px #39FF1455}}
h2{{color:#FF5CB3;font-size:20px;line-height:1.3;margin:44px 0 8px}}
p{{margin-bottom:12px}} a{{color:#00BFFF}} .brand{{color:#FF5CB3;font-weight:700;letter-spacing:2px;text-decoration:none}}
.dim{{color:#999;font-size:14px}}
label{{display:block;color:#999;font-size:14px;margin-bottom:4px}}
input{{font:inherit;font-size:20px;font-weight:700;color:#fff;background:#141414;border:1px solid #444;border-radius:6px;padding:10px 14px;width:100%}}
input:focus,i:focus-visible,summary:focus-visible{{outline:2px solid #00BFFF;outline-offset:2px}}
.facts{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:18px 0 6px}}
.facts b{{display:block;color:#fff;font-size:clamp(17px,4.6vw,24px);line-height:1.25}} .facts span{{color:#999;font-size:13px}}
.plot{{position:relative;margin-top:40px}}
.bars{{display:flex;height:170px;border-bottom:1px solid #444}}
.bars i{{flex:1;display:flex;align-items:flex-end;justify-content:center;cursor:default}}
.bars b{{display:block;width:calc(100% - 2px);max-width:20px;background:#2bb81a;border-radius:4px 4px 0 0}}
.bars i:hover b,.bars i:focus b{{background:#7be86c}}
.ax{{display:flex;justify-content:space-between;color:#999;font-size:13px;margin:4px 0 8px}}
.tip{{position:absolute;top:-32px;transform:translateX(-50%);background:#1c1c1c;border:1px solid #444;border-radius:6px;padding:3px 9px;font-size:13px;color:#bbb;white-space:nowrap;pointer-events:none;display:none}}
.tip b{{color:#fff}}
summary{{color:#999;font-size:14px;cursor:pointer;width:max-content}}
table{{border-collapse:collapse;width:100%;margin:10px 0 12px}} th{{text-align:left;color:#999;font-size:13px;font-weight:400}}
td,th{{padding:8px 10px 8px 0;border-bottom:1px solid #262626;vertical-align:top}} td:last-child,th:last-child{{text-align:right;padding-right:0;white-space:nowrap}}
details table{{width:200px}} td span{{color:#999;font-size:14px;display:block}}
</style>
</head>
<body>
<main>
<a class="brand" href="/">DIAL·A·DEAD</a>
<h1>Every song had a life. Look one up.</h1>
<p>Pick a song to see the years it was played, when it vanished and when it came back. Counted from {len(shows):,} nights on tape.</p>

<label for="q">Song</label>
<input id="q" list="all" value="Dark Star" autocomplete="off" spellcheck="false">
<datalist id="all">{''.join(f'<option value="{E(k)}">' for k in sorted(songs))}</datalist>
<div class="facts" id="f"><div><b>{len(star)}</b><span>nights on tape</span></div><div><b>{nice(star[0])}</b><span>first on tape</span></div><div><b>{nice(star[-1])}</b><span>last on tape</span></div></div>
<div class="plot" id="p1"><div class="bars">{cols(Counter(d[:4] for d in star), 'nights')}</div>{AX}<div class="tip"></div></div>
<p id="n" class="dim">Longest gap between tapes: {nice(gap(star)[1])} to {nice(gap(star)[2])}.</p>
<p><a id="go" href="/?date={star[-1]}">Play its last night, {nice(star[-1])}</a><br><a id="ev" href="/?song=Dark+Star">Play all {len(star)} in order</a></p>
<div id="t">{table(Counter(d[:4] for d in star), 'Nights')}</div>

<div id="lg"><h2>Longest versions</h2>
<p><a id="lm" href="{E(mix('Dark Star'))}">Play them in a row</a></p>
<table id="lt"><tr><th>Night</th><th>Length</th></tr>
{''.join(f'<tr><td><a href="/?date={d}">{nice(d)}</a></td><td>{clock(s)}</td></tr>' for d, s in longest['Dark Star'][:5])}
</table></div>

<h2>Gone for years, then back</h2>
<p>The longest gaps between two nights on tape, for songs found on 40 or more.</p>
<table><tr><th>Song</th><th>Away</th></tr>
{''.join(f'<tr><td>{E(k)}<span><a href="/?date={a}">{nice(a)}</a> to <a href="/?date={b}">{nice(b)}</a></span></td><td>{n / 365.25:.1f} years</td></tr>' for (n, a, b), k in back)}
</table>

<h2>Nights on tape, by year</h2>
<div class="plot" id="p2"><div class="bars">{cols(yr, 'nights')}</div>{AX}<div class="tip"></div></div>
{table(yr, 'Nights')}

<h2>Take the data</h2>
<table><tr><th>File</th><th>Size</th></tr>
{''.join(f'<tr><td><a href="/datasets/{f}" download>{f}</a><span>{d}</span></td><td>{size(sizes[f])}</td></tr>' for f, n, d, m in SETS)}
</table>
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
print(f'{len(shows)} shows, {len(songs)} songs, {perf} performances', sizes, [(k, g) for g, k in back])
