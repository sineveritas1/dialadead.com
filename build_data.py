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
KIND = {'sbd': 'soundboard', 'mix': 'soundboard + audience', 'mtx': 'matrix', 'aud': 'audience'}
sizes = {
  'shows.csv': out('shows.csv', ['date', 'venue', 'city', 'recording_type', 'archive_org_id', 'play_url'],
      [[k, s['venue'], s['city'], KIND.get(s['type'], s['type']), s['id'], f'{SITE}/?date={k}'] for k, s in sorted(shows.items())]),
  'songs.csv': out('songs.csv', ['song', 'shows_on_tape', 'first_on_tape', 'last_on_tape', 'longest_gap_days', 'gap_from', 'gap_to'],
      [[k, len(v), v[0], v[-1], *gap(v)] for k, v in sorted(songs.items())]),
  'performances.csv': out('performances.csv', ['date', 'song'], sorted((d, k) for k, v in songs.items() for d in v))}

longest = json.load(open('longest.json'))   # build_lengths.py
sizes['longest_versions.csv'] = out('longest_versions.csv', ['song', 'rank', 'date', 'seconds', 'venue', 'city', 'may_include_jam_after'],
      [[k, i + 1, d, s, shows[d]['venue'], shows[d]['city'], 'yes' if jam else ''] for k, v in longest.items() for i, (d, s, *jam) in enumerate(v) if d in shows])
clock = lambda s: f'{s // 60}:{s % 60:02d}'

# The orb's numbers as a table, and the two nights that measured most alike (build_orbs.py; the same gap as functions/_feel.js).
orbs = json.load(open('orbs.json'))['shows']; ranks = {k: v for k, v in json.load(open('orb/match.json')).items() if None not in v}
import setlist_pages
def where(k):
    if k in shows: return shows[k]['venue'], shows[k]['city']
    s = (setlist_pages.load().get(k) or [{}])[0]; return s.get('venue', ''), s.get('city', '')
def feel(k):
    o = orbs[k]; n = o['numbers']; g = lambda a: n.get(a, ''); top = n.get('top', ['', '']); sp = n.get('split', ['', '']); r = o['rank'] if not o.get('partial') else {}
    return [k, *where(k), g('songs'), g('length'), g('stretch'), round(n['flow'] * 100) if 'flow' in n else '', g('back'), g('song'), *sp, *top, *(r.get(a, '') for a in ('length', 'stretch', 'flow', 'back', 'jerry')), 'part' if o.get('partial') else 'full', 'yes' if k in shows else 'no']
def closest():
    K = list(ranks); near = {}
    for i, a in enumerate(K):
        p, q, r, s, t = ranks[a]
        for b in K[i + 1:]:
            v = ranks[b]; d = abs(p - v[0]) + abs(q - v[1]) + abs(r - v[2]) + abs(s - v[3]) + abs(t - v[4])
            if d < near.get(a, (999,))[0]: near[a] = (d, b)
            if d < near.get(b, (999,))[0]: near[b] = (d, a)
    both = lambda a, b: near[b][0] == near[a][0]      # as close as anything gets for either of them
    rows = {(min(a, b), max(a, b)): (d / 5, 'yes' if both(a, b) else 'no') for a, (d, b) in near.items()}
    return sorted(([d, a, *where(a), b, *where(b), abs(int(a[:4]) - int(b[:4])), m] for (a, b), (d, m) in rows.items()), key=lambda r: (r[0], r[1]))
pairs = closest()
sizes['feel.csv'] = out('feel.csv', ['date', 'venue', 'city', 'songs', 'minutes', 'minutes_a_song', 'percent_ran_together', 'comeback_shows', 'comeback_song', 'jerry_songs', 'bobby_songs', 'longest_song', 'longest_song_seconds',
      'rank_show_length', 'rank_minutes_a_song', 'rank_ran_together', 'rank_comeback', 'rank_jerry', 'known', 'recording'], [feel(k) for k in sorted(orbs)])
sizes['closest_nights.csv'] = out('closest_nights.csv', ['gap', 'night', 'venue', 'city', 'closest_night', 'closest_venue', 'closest_city', 'years_apart', 'closest_for_both'], pairs)
sizes['song_shapes.csv'] = out('song_shapes.csv', ['song', 'date', 'venue', 'city', 'seconds', 'bpm', 'quietest_at_seconds', 'shape'],
      [[j['song'], v['date'], v['venue'], v['city'], v['measured'].get('seconds', ''), v['measured'].get('bpm') or '', v['measured'].get('quietest_at', ''), v['measured'].get('shape', '')] for j in (json.load(open(f'shape/{s}.json')) for s in ('morning-dew', 'eyes-of-the-world')) for v in j['versions']])
def mix(k):   # link format: parseMix() in index.html
    return '/?mix=' + '~'.join(f'{d}:{urllib.parse.quote_plus(k)}' for d, *_ in longest[k]) + '&name=' + urllib.parse.quote_plus('Longest ' + k)

SETS = [('shows.csv', 'Shows', f'{len(shows):,} concerts: date, venue, city, recording type, Archive.org ID and play link', 'text/csv'),
        ('songs.csv', 'Songs', f'{len(songs):,} songs: shows on tape, first and last date, longest gap', 'text/csv'),
        ('longest_versions.csv', 'Longest versions', f'Up to 10 longest versions for each of {len(longest)} songs, quiet tuning left out', 'text/csv'),
        ('performances.csv', 'Performances', f'{perf:,} rows: every song on every indexed night', 'text/csv'),
        ('feel.csv', 'How each night felt', f'{len(orbs):,} nights: the five numbers behind each orb, and where each ranks against the shows around it. “part” in the column known means we only have a piece of that night', 'text/csv'),
        ('closest_nights.csv', 'Closest nights', f'{len(pairs):,} pairs: each full night and the one that measured most like it, closest first', 'text/csv'),
        ('song_shapes.csv', 'Song shapes', 'Every version of Morning Dew and Eyes of the World: length, tempo, quietest moment and a line that shows how loud it was from start to end', 'text/csv')]
# What is not a table of ours: bigger files with lists inside, or data under someone else's license.
MORE = [('setlists/1977.json', 'Setlists in the order played', 'One file a year, 1965 to 1995. Source: gdshowsdb, MIT license', f'{SITE}/setlists/1977.json'),
        ('orbs.json', 'Orbs', 'Every orb’s numbers, ranks and five colors', f'{SITE}/orbs.json'),
        ('shape/morning-dew.json', 'The Shape of Morning Dew', 'Every version in full: loudness, tempo, who was in the band, the songs either side', f'{SITE}/shape/morning-dew.json'),
        ('shape/eyes-of-the-world.json', 'The Shape of Eyes of the World', 'The same for Eyes of the World', f'{SITE}/shape/eyes-of-the-world.json'),
        ('remembers.json', 'The song remembers', 'Eyes of the World, one night at a time. The voice is imagined, the facts are real', f'{SITE}/remembers.json'),
        ('connections/nights.json', 'Nights and topics', 'Each date with its venue page and the topics tied to it', f'{SITE}/connections/nights.json')]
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
.pick{{position:relative}}.pick input{{font:700 17px/1.3 var(--fb);color:var(--a);background:var(--well);border:0;border-radius:16px;box-shadow:var(--well-sh);padding:12px 52px 12px 16px;width:100%}}.pick input::placeholder{{color:var(--dim);font-weight:500}}
#dd{{position:absolute;right:0;top:0;width:50px;height:46px;padding:0;background:none;box-shadow:none}}#dd::after{{content:'';position:absolute;left:18px;top:20px;border:7px solid transparent;border-top:9px solid var(--a);border-bottom:0}}.open #dd::after{{transform:rotate(180deg)}}
.menu{{position:absolute;z-index:5;left:0;right:0;top:calc(100% + 6px);background:var(--pop);color:var(--ink);border:1px solid var(--line);border-radius:16px;box-shadow:0 14px 40px rgba(0,0,0,.35);overflow:hidden}}
.menu #o{{list-style:none;margin:0;padding:0 0 6px;max-height:min(330px,44vh);overflow-y:auto;overscroll-behavior:contain;position:relative}}
#o li{{display:flex;justify-content:space-between;gap:12px;margin:0;padding:9px 16px;cursor:pointer}}#o li span{{color:var(--dim);font-size:14px;white-space:nowrap}}#o li b{{color:var(--a)}}#o li.on,#o li:hover{{background:var(--well)}}#o li.on{{box-shadow:inset 3px 0 var(--a)}}
#o .h{{position:sticky;top:-1px;background:var(--pop);color:var(--b);font-weight:700;font-size:14px;padding:6px 16px;cursor:default}}#o .h:hover{{background:var(--pop)}}.menu #no{{margin:0;padding:14px 16px}}
.az{{display:grid;grid-template-columns:repeat(auto-fit,minmax(25px,1fr));padding:6px 10px;border-bottom:1px solid var(--line)}}.az button{{background:none;box-shadow:none;color:var(--b);font:700 14px/32px var(--fb);padding:0;border-radius:8px}}.az[hidden]{{display:none}}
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
details table{{width:200px;margin:4px 16px 14px}}
</style>
</head>
<body>
<main class="machine doc">
<a class="brand" href="/"><img src="{BRAND}" alt="" width="36" height="36">DIAL·A·DEAD</a>{EASY}
<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › Data Products</div>
<h1>Every song had a life. Look one up.</h1>
<p>Pick a song to see the years it was played, when it vanished and when it came back. Counted from {len(shows):,} nights on tape.</p>

<label for="q">Song</label>
<div class="pick" id="pk"><input id="q" value="Dark Star" role="combobox" aria-expanded="false" aria-controls="o" aria-autocomplete="list" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="go"><button id="dd" tabindex="-1" aria-label="Show all songs"></button>
<div class="menu" id="mn" hidden><div class="az" id="az"></div><p class="dim" id="no" hidden></p><ul id="o" role="listbox" aria-label="Songs"></ul></div></div>
<div class="facts" id="f"><div><b>{len(star)}</b><span>nights on tape</span></div><div><b>{nice(star[0])}</b><span>first on tape</span></div><div><b>{nice(star[-1])}</b><span>last on tape</span></div></div>
<div class="plot" id="p1"><div class="bars">{cols(Counter(d[:4] for d in star), 'nights')}</div>{AX}<div class="tip"></div></div>
<p id="n" class="dim">Longest gap between tapes: {nice(gap(star)[1])} to {nice(gap(star)[2])}.</p>
<p><a id="go" href="/?date={star[-1]}">Play its last night, {nice(star[-1])}</a><br><a id="ev" href="/?song=Dark+Star">Play all {len(star)} in order</a><br><a id="sp" href="/song/dark-star">See every date</a></p>
<div id="t">{table(Counter(d[:4] for d in star), 'Nights')}</div>

<div id="lg"><h2>Longest versions</h2>
<p><a id="lm" href="{E(mix('Dark Star'))}">Play them in a row</a></p>
<p class="dim">Minutes of music: quiet tuning before and after the song is left out, so the track itself can run longer.</p>
<table id="lt"><tr><th>Night</th><th>Length</th></tr>
{''.join(f'<tr><td><a href="/?date={d}">{nice(d)}</a></td><td>{clock(s)}{"*" if jam else ""}</td></tr>' for d, s, *jam in longest['Dark Star'][:5])}
</table><p id="lj" class="dim"{"" if any(len(x) > 2 for x in longest['Dark Star'][:5]) else " hidden"}>* Probably includes the jam that followed: the tape keeps both on one track.</p></div>

<h2>Gone for years, then back</h2>
<p>The longest gaps between two nights on tape, for songs found on 40 or more.</p>
<table><tr><th>Song</th><th>Away</th></tr>
{''.join(f'<tr><td><a href="/song/{slug(k)}">{E(k)}</a><span><a href="/?date={a}">{nice(a)}</a> to <a href="/?date={b}">{nice(b)}</a></span></td><td>{n / 365.25:.1f} years</td></tr>' for (n, a, b), k in back)}
</table>

<h2>Nights on tape, by year</h2>
<div class="plot" id="p2"><div class="bars">{cols(yr, 'nights')}</div>{AX}<div class="tip"></div></div>
{table(yr, 'Nights')}

<h2 id="twins">Two nights that felt the same</h2>
<p>Every full show has five numbers: how long it ran, minutes a song, how much ran together, its biggest comeback, and Jerry or Bobby. We compared all {len(ranks):,} nights that have all five. These pairs came out closest.</p>
<table><tr><th>Nights</th><th>Gap</th></tr>
{''.join(f'<tr><td><a href="/show/{r[1]}">{nice(r[1])}</a> and <a href="/show/{r[4]}">{nice(r[4])}</a><span>{E(r[2])} · {E(r[5])}</span></td><td>{r[0]:.1f}</td></tr>' for r in pairs[:8])}
</table>
<p class="dim">Each number is ranked from 0 to 100 against the shows around it, so a night from 1977 can match one from 1995. The gap is the average difference between the two nights. Zero would be a perfect match.</p>

<h2 id="files">Take the data</h2>
<table><tr><th>File</th><th>Size</th></tr>
{''.join(f'<tr><td><a href="/datasets/{f}" download>{f}</a><span>{d}</span></td><td>{size(sizes[f])}</td></tr>' for f, n, d, m in SETS)}
</table>
<h3>More, as JSON</h3>
<table><tr><th>File</th><th>Size</th></tr>
{''.join(f'<tr><td><a href="/{f}">{E(n)}</a><span>{E(d)}</span></td><td>{size(os.path.getsize(f))}</td></tr>' for f, n, d, u in MORE)}
</table>
<p>AI assistants can read every one of the CSV tables in a chat, with sorting and search, through the <a href="/agents">Dial-A-Dead connector</a>. Ask: “What two Dead shows were most alike?”</p>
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
const ALL={json.dumps([[k, len(songs[k])] for k in sorted(songs, key=lambda k: k.lower())], ensure_ascii=False, separators=(',', ':'))}, N=s=>s.toLowerCase().replace(/&/g,'and').replace(/['’.,!?()-]/g,'').trim();
const q=$('#q'), o=$('#o'), pk=$('#pk'); let cur='Dark Star', at=-1, hits=[];
const X=s=>s.replace(/[&<>"]/g,c=>'&#'+c.charCodeAt()+';'), L1=k=>/[a-z]/i.test(k[0])?k[0].toUpperCase():'#';
// names that start with it, then any word that does, then first letters (GDTRFB), then anywhere
function find(v){{
  const w=N(v), R=[[],[],[],[]]; if(!w) return ALL;
  for(const x of ALL){{const n=N(x[0])+(x[0]==='Satisfaction'?' i cant get no':''), i=n.split(/\\s+/).map(a=>a[0]).join('');
    const g=n.startsWith(w)?0:(' '+n).includes(' '+w)?1:w.length>1&&i.startsWith(w)?2:w.length>2&&n.includes(w)?3:-1; if(g>=0) R[g].push(x);}}
  return w.length===1&&R[0].length?R[0]:R.flat();
}}
function bold(k,v){{const i=v?(' '+k.toLowerCase()).indexOf(' '+v.toLowerCase()):-1;return i<0?X(k):X(k.slice(0,i))+'<b>'+X(k.slice(i,i+v.length))+'</b>'+X(k.slice(i+v.length));}}
function on(i,jump){{
  o.querySelector('.on')?.classList.remove('on');at=i;const l=o.querySelector(`[data-i="${{i}}"]`);
  q.setAttribute('aria-activedescendant',l?l.id:'');if(!l) return;l.classList.add('on');
  const y=l.offsetTop,h=l.offsetHeight;if(jump) o.scrollTop=y-34;else if(y<o.scrollTop+34) o.scrollTop=y-34;else if(y+h>o.scrollTop+o.clientHeight) o.scrollTop=y+h-o.clientHeight;
}}
function menu(v){{
  v=v.trim();hits=find(v);let c='';
  o.innerHTML=hits.map(([k,n],i)=>(!v&&L1(k)!==c?`<li class="h" role="presentation" data-l="${{c=L1(k)}}">${{c}}</li>`:'')+`<li role="option" id="o${{i}}" data-i="${{i}}" aria-selected="${{k===cur}}"><span style="color:inherit;font-size:inherit;white-space:normal">${{bold(k,v)}}</span><span>${{n}} night${{n===1?'':'s'}}</span></li>`).join('');
  $('#az').hidden=!!v;$('#no').hidden=!!hits.length;$('#no').textContent=hits.length?'':'No song like that on tape. Try fewer letters.';
  $('#mn').hidden=false;pk.classList.add('open');q.setAttribute('aria-expanded',true);o.scrollTop=0;
  on(v?(hits.length?0:-1):hits.findIndex(x=>x[0]===cur),!v);
}}
function shut(){{$('#mn').hidden=true;pk.classList.remove('open');q.setAttribute('aria-expanded',false);q.removeAttribute('aria-activedescendant');q.value=cur;q.placeholder='';}}
function take(i){{if(!hits[i]) return;cur=hits[i][0];shut();q.blur();pick(cur);}}
$('#az').innerHTML=[...new Set(ALL.map(x=>L1(x[0])))].map(c=>`<button tabindex="-1">${{c}}</button>`).join('');
q.addEventListener('focus',()=>{{q.value='';q.placeholder='Type a song, or pick one';menu('');}});
q.addEventListener('click',()=>{{if($('#mn').hidden){{q.value='';menu('');}}}});
q.addEventListener('input',()=>menu(q.value));q.addEventListener('blur',()=>setTimeout(()=>{{if(!pk.contains(document.activeElement)) shut();}},0));
q.addEventListener('keydown',e=>{{
  const d={{ArrowDown:1,ArrowUp:-1}}[e.key];
  if(d){{e.preventDefault();if($('#mn').hidden) menu('');else if(hits.length) on((at+d+hits.length)%hits.length);}}
  else if(e.key==='Enter'){{e.preventDefault();take(at);}}else if(e.key==='Escape'){{shut();q.blur();}}
}});
// pressing inside the list must not take the focus (and the keyboard) away from the box
$('#mn').addEventListener('mousedown',e=>e.preventDefault());$('#dd').addEventListener('mousedown',e=>e.preventDefault());
$('#dd').addEventListener('click',()=>$('#mn').hidden?menu(''):(shut(),q.blur()));
$('#az').addEventListener('click',e=>{{const b=e.target.closest('button'),h=b&&o.querySelector(`[data-l="${{b.textContent}}"]`);if(h){{o.scrollTop=0;o.scrollTop=h.nextElementSibling.offsetTop-h.offsetHeight;}}}});
o.addEventListener('click',e=>{{const l=e.target.closest('[data-i]');if(l) take(+l.dataset.i);}});
document.addEventListener('pointerdown',e=>{{if(!pk.contains(e.target)&&!$('#mn').hidden) shut();}});
async function pick(k){{
  db||=fetch('/songs.json').then(r=>r.json()).catch(e=>{{db=null;throw e;}});
  let j;try{{j=await db;}}catch(e){{$('#n').textContent='The song list did not load. Try again.';return;}}
  if(k!==cur||!j.s[k]) return;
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
  const L=(await lens)[k]; if(k!==cur) return;
  $('#lg').hidden=!L; if(!L) return;
  $('#lm').href='/?mix='+L.map(([d])=>d+':'+encodeURIComponent(k)).join('~')+'&name='+encodeURIComponent('Longest '+k);
  const T=$('#lt');while(T.rows.length>1) T.deleteRow(1);
  $('#lj').hidden=!L.slice(0,5).some(x=>x[2]);
  for(const [d,s,j] of L.slice(0,5)){{const r=T.insertRow(),a=document.createElement('a');a.href='/?date='+d;a.textContent=fmt(d);r.insertCell().append(a);r.insertCell().textContent=Math.floor(s/60)+':'+String(s%60).padStart(2,'0')+(j?'*':'');}}
}}
</script>
</body>
</html>
'''
open('data.html', 'w').write(page)
# The list behind the MCP tool dead_data (functions/_data.js).
def table_of(f, n, d):
    with open(f'datasets/{f}', newline='') as h: r = csv.reader(h); head = next(r); rows = sum(1 for _ in r)
    return {'table': f[:-4], 'title': n, 'about': d, 'columns': head, 'rows': rows, 'url': f'{SITE}/datasets/{f}'}
json.dump({'tables': [table_of(f, n, d) for f, n, d, m in SETS], 'files': [{'title': n, 'about': d, 'url': u} for _, n, d, u in MORE], 'license': LICENSE, 'credit': 'Dial-A-Dead, https://dialadead.com/data'},
          open('datasets/index.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open('datasets/LICENSE.txt', 'w').write(f'''The CSV files in this folder are by Dial-A-Dead (NeonDeadhead), under Creative Commons Attribution 4.0 International.
{LICENSE}

Use them for anything. Please credit: {CITE}

They were compiled from the tape listings in the Grateful Dead collection at Archive.org and count nights that
survive on tape, not every concert played. The license does not cover the recordings themselves.
''')
print(f'{len(shows)} shows, {len(songs)} songs, {perf} performances', sizes, [(k, g) for g, k in back])
from build_markdown import main as md; md()
