"""
build_orbs.py: one orb for every show. Writes orbs.json; build_pages.py draws it on the show and year pages. Run it after changing setlists/.

Five numbers a show, each ranked against the 30 shows before and the 30 after it, so every color is used equally often and no era is all one color:
  length    minutes of music on the tape (.tracks_cache.json, written by build_lengths.py; without it the tape numbers already in orbs.json are kept). Left out when the tape lacks a fifth of the setlist, or holds far more than it
  stretch   minutes a song, from the same tape
  flow      share of songs that ran straight into the next
  back      the biggest comeback: the most shows any song of the night had been away (as a log), and which song it was
  jerry     Jerry's share of the songs that were clearly his or Bobby's to sing (JERRY, BOBBY; songs they shared or others sang don't count)
Chosen in January 2027 from 18 candidates, for evenness, for telling a show from its neighbors and for overlapping little with each other. "How hard the setlist was to guess" went out (it mostly repeated
how long songs had been away), and so did the average of those gaps: one named song says more. The color scale was tested too: evening it out made the orbs duller, so it stays.
Measured, never a mood we claim. Every show gets an orb. With no full setlist the songs are read from the labels on the tape ('from': 'tape'),
stage talk left out, and these partial nights ('partial': 1) are ranked against each other:
next to full concerts they would all be violet. They never move another night's colors. What can't be known is left out and the page
says so: one missing number takes the middle of the others, and with more missing the known colors repeat.
"""
import bisect, collections as C, hashlib, json, math, os, re, statistics as st
import setlist_pages as S
READS, FIRST, NEAR = ['length', 'stretch', 'flow', 'back', 'jerry'], 60, 30
JERRY = set('''Alabama Getaway|Althea|Believe It or Not|Bertha|Big Railroad Blues|Bird Song|Black Muddy River|Black Peter|Brokedown Palace|Brown-Eyed Women|Built to Last|Candyman|Casey Jones|China Cat Sunflower|China Doll|Cold Rain and Snow|Comes a Time|Cosmic Charlie|Crazy Fingers|Cream Puff War|Cryptical Envelopment|Dark Star|Days Between|Deal|Death Don't Have No Mercy|Deep Elem Blues|Dire Wolf|Doin' That Rag|Don't Ease Me In|Dupree's Diamond Blues|Eyes of the World|Fire on the Mountain|Foolish Heart|Franklin's Tower|Friend of the Devil|Goin' Down the Road Feeling Bad|He Was a Friend of Mine|He's Gone|Help on the Way|Here Comes Sunshine|High Time|I Fought the Law|I Know You Rider|I've Been All Around This World|If the Shoe Fits|Iko Iko|It Must Have Been the Roses|It's All Over Now, Baby Blue|It's a Sin|Jack-A-Roe|Keep Your Day Job|Knockin' on Heaven's Door|Lazy River Road|Liberty|Loose Lucy|Loser|Lucy in the Sky with Diamonds|Might as Well|Mission in the Rain|Mississippi Half-Step|Morning Dew|Mountains of the Moon|New Speedway Boogie|Nobody's Fault But Mine|Oh Babe It Ain't No Lie|Peggy-O|Ramble On Rose|Ripple|Rosa Lee McFall|Row Jimmy|Scarlet Begonias|Shakedown Street|She Belongs to Me|Ship of Fools|Sing Me Back Home|Sitting on Top of the World|So Many Roads|St. Stephen|Stagger Lee|Standing on the Moon|Stella Blue|Sugaree|Tennessee Jed|Terrapin Station|That Would Be Something|The Mighty Quinn (Quinn the Eskimo)|The Wheel|They Love Each Other|Till the Morning Comes|To Lay Me Down|Touch of Grey|U.S. Blues|Uncle John's Band|Visions of Johanna|Wave That Flag|West L.A. Fadeaway|Wharf Rat|When Push Comes to Shove|You Win Again'''.split('|'))
BOBBY = set('''All Along the Watchtower|Around and Around|Beat It On Down the Line|Big River|Black Throated Wind|Born Cross-Eyed|C.C. Rider|Cassidy|Corrina|Dancing in the Street|Dark Hollow|Desolation Row|Easy Answers|El Paso|Estimated Prophet|Eternity|Feel Like a Stranger|Good Golly Miss Molly|Greatest Story Ever Told|Hell in a Bucket|I Need a Miracle|It's All Over Now|Johnny B. Goode|Lazy Lightnin'|Let It Grow|Little Red Rooster|Looks Like Rain|Lost Sailor|Mama Tried|Man Smart (Woman Smarter)|Me and Bobby McGee|Me and My Uncle|Mexicali Blues|Monkey and the Engineer|My Brother Esau|New Minglewood Blues|New Potato Caboose|On the Road Again|One More Saturday Night|Picasso Moon|Playing in the Band|Promised Land|Queen Jane Approximately|Saint of Circumstance|Samson and Delilah|Satisfaction|Silver Threads and Golden Needles|Spoonful|Stuck Inside of Mobile with the Memphis Blues Again|Sugar Magnolia|Sunshine Daydream|Supplication|The Last Time|The Music Never Stopped|The Other One|The Race Is On|Throwing Stones|Truckin'|Victim or the Crime|Walkin' Blues|Wang Dang Doodle|Weather Report Suite Part 1|When I Paint My Masterpiece'''.split('|'))
LATER = {'Turn On Your Love Light', "Good Lovin'", 'Smokestack Lightning', "I'm a King Bee", 'The Same Thing', 'In the Midnight Hour'}   # Pigpen's, then Bobby's
def who(s, day): return 'j' if s in JERRY else 'b' if s in BOBBY or s in LATER and day > '1974' else ''
def sung(songs, day):
    j, b = (sum(who(s, day) == x for s in songs) for x in 'jb'); return {'jerry': round(j / (j + b), 3), 'split': [j, b]} if j + b >= 4 else {}
AWAY = re.compile(r'^(Drums|Space|Feedback|Unidentified.*|.*\bJam|.*Reprise)$')     # not songs that go away and come back
def comeback(songs, k, last):
    g = [(k - last[s], s) for s in songs if s in last and not AWAY.match(s)]; n, s = max(g, default=(0, '')); return {'back': n, 'song': s} if n else {}

TALK = re.compile(r'interview|talking|\braps?\b|banter|tuning|announce|introduc|discussion|commercial|crowd|wife shows', re.I)
def from_tape(tracks, day, known):
    """Songs (matched to setlist names where possible), minutes a song, and how much ran together, from a tape's own labels."""
    from build_songs import titles
    tracks = once(tracks); t = [(n, s) for n, s in tracks if not TALK.search(n)] or tracks; v = [s for _, s in t if s and s > 90] or [s for _, s in t if s]
    names = titles([n for n, _ in t], day); seg = sum('>' in n for n, _ in t)
    return {'n': len(names) or len(t), 'named': bool(names), 'songs': [s for s in names if S.bare(s) in known], 'stretch': round(sum(v) / len(v) / 60, 2) if v else None, 'flow': round(min(1, seg / max(1, len(names))), 3) if seg else None}

_w = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
def once(tracks):
    """Some recordings hold every track twice, in two MP3 sizes."""
    out = []
    for n, s in tracks:
        if not any(_w(a) == _w(n.replace('_vbr', '')) and abs((b or 0) - (s or 0)) < 11 for a, b in out): out.append((n, s))
    return out if len(out) < .7 * len(tracks) else tracks
def music(tracks):
    """Tracks with music on them: [name, seconds]. Stage talk and tuning with no song name are left out."""
    from build_songs import canon, clean_name
    names = lambda n: [canon(p) for p in re.split(r'\s*>\s*', clean_name(n)) if p.strip()]
    return [(names(n), s) for n, s in once(tracks) if s and s > 90 and not (TALK.search(n) and len(n.split()) < 6)]
def longest(m, songs, best, cut):
    """The longest single song on the tape. A track that may hold two songs (the next one has no track of its own, or it runs longer than the record build_lengths.py checked) doesn't count. cut: the seconds of music in a track, where build_lengths.py measured it."""
    m = [(t, cut.get(s, s)) for t, s in m]
    have = {_w(n) for t, _ in m for n in t}; nxt = {}
    for a, b in zip(songs, songs[1:] + ['']): nxt.setdefault(_w(a), []).append(b)
    for t, s in sorted(m, key=lambda x: -x[1]):
        if len(t) == 1 and '/' not in t[0] and s <= best.get(t[0], 9e9) and _w(t[0]) in nxt and not re.match('Drums|Space', t[0]) and all(not b or _w(b) in have for b in nxt[_w(t[0])]): return {'top': [t[0], s]}
    return {}

def main():
    raw = S.load(); days = {}
    for d in sorted(raw):
        sets = [t for x in raw[d] for t in x['sets'] if t['songs']]
        if sets: days[d] = sets
    N = list(days.items()); last, R, X = {}, {}, {}
    try: old = json.load(open('orbs.json', encoding='utf-8'))['shows']
    except (OSError, ValueError): old = {}
    T = json.load(open('.tracks_cache.json')) if os.path.exists('.tracks_cache.json') else None
    import build_lengths as Z; CUT = Z.measured(T, Z.load(Z.WAVES)) if T else {}
    full = lambda d: sum(S.bare(s) != S.UNKNOWN for t in days.get(d, []) for s in t['songs'])
    known = {S.bare(s) for x in days.values() for t in x for s in t['songs']}; shows = json.load(open('shows.json')); best = {a: v[0][1] + 2 for a, v in json.load(open('longest.json')).items() if v}
    tapes = {d: from_tape(T[d][1], d, known) for d in shows if full(d) < 5 and T.get(d)} if T else {}; todo = sorted(tapes)
    def tape(d, k):
        x = tapes[d]; v = [s for _, s in music(T[d][1])]; r = {'songs': x['n'], 'length': round(sum(v) / 60) if v else None, 'stretch': x['stretch'], 'flow': x['flow']}
        if k >= FIRST: r |= comeback([S.bare(s) for s in x['songs']], k, last)
        r |= sung([S.bare(s) for s in x['songs']], d); X[d] = {a: b for a, b in r.items() if b is not None}
    for k, (d, sets) in enumerate(N):
        while todo and todo[0] <= d: tape(todo.pop(0), k)
        q = [s for t in sets for s in t['songs'] if S.bare(s) != S.UNKNOWN]; r = {}
        if len(q) >= 5:
            b = [S.bare(s) for s in q]; r = {'songs': len(q), 'flow': round(sum(s.endswith(' >') for s in q) / len(q), 3), **(comeback(b, k, last) if k >= FIRST else {}), **sung(b, d)}
            if T is None: r |= {a: old[d]['numbers'][a] for a in ('length', 'stretch', 'top') if a in old.get(d, {}).get('numbers', {})}
            elif d in T and T[d]:
                m = music(T[d][1]); v = [s for _, s in m]; have = {_w(n) for t, _ in m for n in t}; sq = {_w(s) for s in b}
                if len(v) >= 5: r['stretch'] = round(sum(v) / len(v) / 60, 2); r |= longest(m, b, best, CUT.get(d, {}))
                if len(v) >= 5 and (len(sq & have) >= .8 * len(sq) or len(v) >= .9 * len(q)) and len(v) < 1.4 * len(q): r['length'] = round(sum(v) / 60)
        for s in q: last[S.bare(s)] = k
        if len(q) >= 5 and sum(a in r for a in READS) >= (3 if d in shows else 2): R[d] = r
        elif any(a in r for a in READS) and d in shows: X[d] = r
    for d in todo: tape(d, len(N))
    if T is None: X = {d: old[d]['numbers'] for d in shows if d not in R and d in old}; tapes = {d: 1 for d in X if old[d].get('from')}
    rank = {}
    for a in READS:
        D = [d for d in R if a in R[d]]
        for i, d in enumerate(D):
            lo = max(0, min(i - NEAR, len(D) - 2 * NEAR - 1)); v = sorted(R[x][a] for x in D[lo:lo + 2 * NEAR + 1]); x = R[d][a]
            rank.setdefault(d, {})[a] = ((bisect.bisect_left(v, x) + bisect.bisect_right(v, x)) / 2) / len(v)
        v = sorted(x[a] for x in X.values() if a in x)
        for d in X:
            if a in X[d]:
                x = X[d][a]; rank.setdefault(d, {})[a] = ((bisect.bisect_left(v, x) + bisect.bisect_right(v, x)) / 2) / len(v)
    part = set(X); R = dict(sorted({**R, **X}.items()))
    def five(r):
        have = [r[a] for a in READS if a in r]; gaps = iter(range(5)); return [r[a] if a in r else st.median(have) if len(have) > 3 else have[next(gaps) % len(have)] for a in READS]
    from build_remembers import color
    out = {d: {'numbers': R[d], 'rank': {a: round(rank[d][a] * 100) for a in READS if a in R[d]},
               'colors': [color(t) for t in five(rank[d])], **({'from': 'tape', **({'unnamed': 1} if (old[d].get('unnamed') if T is None else not tapes[d]['named']) else {})} if d in tapes else {}), **({'partial': 1} if d in part else {})} for d in R}
    seen = set()
    for d in list(out):     # a few nights with no tape and a short setlist come out the same: only the first keeps its orb
        c = tuple(out[d]['colors'])
        if c in seen and d not in shows: del out[d]
        seen.add(c)
    json.dump({'what': 'One orb for every Grateful Dead show: five measured numbers and the five colors they make.', 'numbers': {'songs': 'songs played', 'length': 'minutes of music on the tape', 'stretch': 'minutes a song', 'top': 'the longest single song on the tape and its seconds, where it has a track to itself', 'flow': 'share of songs that ran straight into the next', 'back': 'the biggest comeback: how many shows a song of the night had been away', 'song': 'the song that came back', 'jerry': "Jerry Garcia's share of the songs clearly sung by him or Bob Weir", 'split': '[Jerry songs, Bobby songs]'},
               'rank': '0 to 100 against the 30 shows before and the 30 after, or, where partial is set, against the other nights we only know in part (from: tape means read from the tape, with no full setlist). Colors run from violet (lowest) through blue, green and orange to pink (highest), in the order length, stretch, flow, back, jerry.', 'license': 'https://creativecommons.org/licenses/by/4.0/', 'shows': out}, open('orbs.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(out)} orbs')

# drawing ------------------------------------------------------------------------------------------------------------------------------
_O = {}
def orbs():
    if not _O: _O.update(json.load(open('orbs.json', encoding='utf-8'))['shows'])
    return _O

_F, _T = {}, {}
NTH = ['Longest'] + [f'{x}-longest' for x in 'Second Third Fourth Fifth Sixth Seventh Eighth Ninth Tenth'.split()]
clock = lambda x: f'{x // 60}:{x % 60:02d}'
def standouts():
    """The one true thing on top of each orb: the best reason we have to play that night. The owner's order: first or last time on tape, a comeback of 50+ shows, longest of its year, top 10 longest on tape. Nights with none get no line: the longest song and the comeback have their own lines below. Within a kind, the rarer fact, then the better-known song."""
    if _F: return _F
    J = json.load(open('songs.json', encoding='utf-8')); on = {k: sorted(J['d'][int(x, 36)] for x in v.split(',')) for k, v in J['s'].items()}; best = {}
    def add(d, kind, rank, text):
        if d not in best or (kind, rank) < best[d][:2]: best[d] = (kind, rank, text)
    O = orbs(); ok = lambda s: not re.match(r'(Drums|Space)$', s)
    for d, o in O.items():
        n = o['numbers']
        if n.get('back', 0) >= 50 and not o.get('from'): add(d, 2, -n['back'], f'{n["song"]} came back after {n["back"]:,} shows')
    for s, v in json.load(open('longest.json', encoding='utf-8')).items():
        if ok(s) and len(on.get(s, [])) >= 30:
            for i, (d, t, *jam) in enumerate(v[:10]): add(d, 4, (i, -len(on[s])), f'{NTH[i]} {s} on tape, {clock(t)}' + (' (probably with the jam after it)' if jam else ''))
    for s, v in on.items():
        if ok(s) and len(v) >= 10: add(v[0], 1, -len(v), f'First {s} on tape'); add(v[-1], 1, -len(v), f'Last {s} on tape')
    for y in sorted({d[:4] for d in O}):
        for i, (a, what) in enumerate((('length', 'Longest show'), ('stretch', 'Longest songs'))):
            r = sorted((-o['numbers'][a], d) for d, o in O.items() if d[:4] == y and a in o['numbers'] and not o.get('partial'))
            if len(r) >= 15: add(r[0][1], 3, i, f'{what} of {y}')
    _F.update({d: x[2] for d, x in best.items()}); return _F
def line(k): return standouts().get(k, 'We only have part of this night' if orbs()[k].get('partial') else '')

def twin(k):
    """The full night that measured most like this one: (date, venue, city, colors). The same sum as alike() in functions/_feel.js."""
    if not _T:
        shows = json.load(open('shows.json', encoding='utf-8')); O = orbs(); R = {d: [o['rank'].get(a) for a in READS] for d, o in O.items() if d in shows and not o.get('partial')}
        for a, v in R.items():
            have = [i for i in range(5) if v[i] is not None]; near = (999, '')
            for b, w in R.items():
                s = 0
                for i in have:
                    if w[i] is None: break
                    s += abs(v[i] - w[i])
                    if s > near[0]: break
                else:
                    if b != a and (s, b) < near: near = (s, b)
            if near[1]: b = near[1]; _T[a] = [b, shows[b]['venue'], shows[b]['city'], O[b]['colors']]
    return _T.get(k)

def facts(o):
    n = o['numbers']; w = ('track' if o.get('unnamed') else 'song') + 's' * (n['songs'] != 1) + (' on the tape' if o.get('from') else '')
    t = lambda m: f'{m // 60} hr {m % 60} min' if m > 59 else f'{m} min'
    return [f'{n["songs"]} {w}' + (f', {t(n["length"])}' if 'length' in n else ', length not known'), (f'{n["stretch"]:.1f} minutes a song on average' if 'stretch' in n else 'song length not known') + (f', longest song {n["top"][0]}, {clock(n["top"][1])}' if 'top' in n else ''),
            f'{n["flow"] * 100:.0f}% ran together' if 'flow' in n else 'not known if songs ran together', (f'{n["song"]}, first time in {n["back"]:,} shows' if n['back'] > 1 else 'every song came from the show before') if 'back' in n else 'no comeback known',
            f'{n["split"][0]} Jerry, {n["split"][1]} Bobby' if 'split' in n else 'Jerry or Bobby not known']

short = lambda k: f'{int(k[5:7])}/{int(k[8:])}/{k[2:4]}'
ball = lambda c: f'radial-gradient(circle at 32% 26%,#fffc,#fff0 34%),radial-gradient(circle,#0000 52%,#0005),conic-gradient({",".join(c + c[:1])})'
def html(k, label):
    o = orbs().get(k)
    if not o: return ''
    c = o['colors']; v = ';'.join(f'--o{i}:{x}' for i, x in enumerate(c))
    return (STYLE + f'<div class="ring" id="ring" data-c="{",".join(c)}" style="{v}"><canvas id="cv" aria-hidden="true"></canvas><div><b>{label}</b></div></div>'
            + (f'<p class="orbl">{line(k)}</p>' if line(k) else '') + f'<div class="keyc">' + ''.join(f'<span><i style="background:{x}"></i>{t}</span>' for x, t in zip(c, facts(o))) + '</div>'
            + (f'<a class="twin" href="/show/{w[0]}"><i style="background:{ball(w[3])}"></i><span>Most like it<b>{short(w[0])} · {w[1]}</b>{w[2]}</span></a>' if (w := twin(k)) else '') +
            f'<script src="/orb.js?v={VER}" defer></script>')

def dot(k):
    o = orbs().get(k)
    return f'<i class="orb" style="--g:{",".join(o["colors"] + o["colors"][:1])}"></i>' if o else '<i class="orb none"></i>'

DOT_CSS = '<style>.shows .orb{display:inline-block;width:22px;height:22px;border-radius:50%;margin-right:9px;vertical-align:-6px;background:radial-gradient(circle at 32% 26%,#fffc,#fff0 34%),radial-gradient(circle,#0000 52%,#0005),conic-gradient(var(--g))}.shows .orb.none{background:none;border:1px dashed var(--dim);box-sizing:border-box}</style>'

from build_remembers import ORB, ORB_CSS
SCRIPT = ("// Written by build_orbs.py from ORB in build_remembers.py. The orb on every show page: push it.\n{const $=i=>document.getElementById(i), calm=matchMedia('(prefers-reduced-motion: reduce)').matches, hex=h=>[1,3,5].map(k=>parseInt(h.slice(k,k+2),16)/255);\n"
          "let E=.55, level=.55, want=$('ring').dataset.c.split(','), flow=.15, draw=()=>{};\n" + ORB + 'window.setOrb=c=>{want=c;draw();};\n}\n')
VER = hashlib.sha1(SCRIPT.encode()).hexdigest()[:8]
STYLE = '<style>' + ORB_CSS + '.ring{max-width:min(300px,74vw);margin-top:2px}.ring canvas{touch-action:pan-y}.ring b{font-size:clamp(24px,7.4vw,32px)}.orbl{text-align:center;font-weight:700;font-size:19px;color:var(--ink);margin:0 auto 8px;max-width:30em;text-wrap:balance}.keyc{display:flex;flex-wrap:wrap;gap:5px 14px;justify-content:center;text-align:center;font-size:14px;margin:8px 0}.keyc i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:6px;vertical-align:-1px}.twin{display:flex;align-items:center;gap:12px;width:fit-content;max-width:100%;margin:14px auto 18px;text-align:left;font-size:13px;color:var(--dim);text-decoration:none}.twin i{width:46px;height:46px;border-radius:50%;flex:none}.twin b{display:block;font-size:15px;color:var(--c)}</style>'
# What feel_show draws inside an AI chat. Like mcp-player.html it runs in the host app's sandbox, so nothing may load from outside.
CHAT = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="only dark">
<meta name="darkreader-lock">
<title>Dial-A-Dead orb</title>
<!-- Generated by build_orbs.py. Don't hand-edit. Served by functions/mcp.js as ui://dial-a-dead/orb. -->
<style>
*{margin:0;padding:0;box-sizing:border-box}
html{background:linear-gradient(transparent,transparent)}
:root{color-scheme:only dark;--fd:ui-rounded,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}
body{background:radial-gradient(60% 200px at 0 20px,#FF14934d,transparent),radial-gradient(60% 220px at 100% 90px,#00BFFF40,transparent),#0a0a0c;color:#eee;font:600 14px/1.4 var(--fd);padding:16px;border-radius:24px;box-shadow:inset 0 2px 2px rgba(255,255,255,.4)}
.top{display:flex;justify-content:space-between;gap:10px;align-items:center}
.brand{color:#39FF14;font-weight:900}
a{color:#fff;text-decoration:none;border-radius:14px;padding:6px 12px;font-size:12px;background:radial-gradient(92% 60% at 50% 0,rgba(255,255,255,.42),rgba(255,255,255,.12) 62%,rgba(255,255,255,.05) 65%),rgba(20,20,24,.45);box-shadow:inset 0 1px 1px rgba(255,255,255,.65),0 4px 9px rgba(0,0,0,.45)}
a:focus-visible{outline:2px solid #00BFFF;outline-offset:1px}
@@CSS@@.ring{max-width:min(280px,74vw)}.ring canvas{touch-action:pan-y}.ring b{font-size:30px}
#venue{color:#00BFFF;text-align:center}
#line{text-align:center;margin:6px auto 10px;max-width:30em;font-size:16px}
ul{list-style:none;max-width:26em;margin:0 auto}
li{display:flex;gap:10px;align-items:center;padding:5px 0}
li i{width:14px;height:14px;border-radius:50%;flex:none}
#twin{display:flex;align-items:center;gap:12px;width:fit-content;max-width:100%;margin:12px auto 0;padding:8px 16px 8px 8px;border-radius:30px;text-align:left}#twin i{width:42px;height:42px;border-radius:50%;flex:none}#twin b{display:block;font-size:14px}[hidden]{display:none!important}
</style>
</head>
<body>
<div class="top"><span class="brand">DIAL·A·DEAD</span><a id="open" href="https://dialadead.com" target="_blank" rel="noopener">Play this show</a></div>
<div class="ring" id="ring" data-c="#7030ff,#00c4d6,#14d66e,#ff8a14,#ff1e6e"><canvas id="cv" aria-hidden="true"></canvas><div><b id="date">Dialing…</b></div></div>
<div id="venue"></div>
<div id="line" role="status"></div>
<ul id="facts"></ul>
<a id="twin" target="_blank" rel="noopener" hidden></a>
<script>
// Host messages (MCP Apps: JSON-RPC over postMessage), as in mcp-player.html.
const by=i=>document.getElementById(i), waiting={}; let id=0;
const post=m=>parent.postMessage({jsonrpc:'2.0',...m},'*'), ask=(method,params)=>new Promise((ok,no)=>{waiting[++id]={ok,no};post({id,method,params});});
addEventListener('message',e=>{
  if(e.source!==parent) return;
  const m=e.data; if(!m||m.jsonrpc!=='2.0') return;
  if(m.method==='ui/notifications/tool-result') render(m.params&&m.params.structuredContent);
  else if(m.method==='ui/notifications/tool-cancelled') by('line').textContent='Cancelled.';
  else if(m.method&&m.id!==undefined) post({id:m.id,result:{}});
  else if(waiting[m.id]){const w=waiting[m.id];delete waiting[m.id];m.error?w.no(m.error):w.ok(m.result);}
});
const size=()=>post({method:'ui/notifications/size-changed',params:{width:document.documentElement.scrollWidth,height:Math.ceil(document.body.getBoundingClientRect().height)}});
ask('ui/initialize',{protocolVersion:'2026-01-26',appInfo:{name:'dial-a-dead-orb',version:'1.0.0'},appCapabilities:{availableDisplayModes:['inline']}})
  .then(()=>{post({method:'ui/notifications/initialized',params:{}});new ResizeObserver(size).observe(document.body);}).catch(()=>{});
const day=k=>{const [y,m,d]=k.split('-');return `${+m}/${+d}/${y.slice(2)}`;}, ours=u=>/^https:\/\/dialadead\.com\//.test(u);
function render(s){
  if(!s||!s.colors){by('date').textContent='';by('line').textContent='No show came back. Try asking again.';return;}
  const c=s.colors.filter(x=>/^#[0-9a-f]{6}$/i.test(x)), r=by('ring'); if(c.length!==5) return;
  r.dataset.c=c.join(); c.forEach((x,i)=>r.style.setProperty('--o'+i,x)); if(window.setOrb) setOrb(c);
  by('date').textContent=day(s.date); by('venue').textContent=[s.venue,s.city].filter(Boolean).join(' · '); by('line').textContent=s.feel;
  by('facts').replaceChildren(...s.numbers.map((n,i)=>{const li=document.createElement('li'),b=document.createElement('i');b.style.background=c[i];li.append(b,n.value);return li;}));
  const go=s.play_url||s.page_url, t=s.most_like; if(ours(go)) by('open').href=go; if(!s.play_url) by('open').textContent='See this show';
  by('twin').hidden=!t; if(t&&ours(t.play_url)){by('twin').href=t.play_url;const i=document.createElement('i'), x=document.createElement('span'), b=document.createElement('b'), g=(t.colors||[]).filter(x=>/^#[0-9a-f]{6}$/i.test(x));
    if(g.length===5) i.style.background=`radial-gradient(circle at 32% 26%,#fffc,#fff0 34%),radial-gradient(circle,#0000 52%,#0005),conic-gradient(${[...g,g[0]].join()})`;
    b.textContent=day(t.date)+' · '+t.venue; x.append('Most like it',b,t.city||''); by('twin').replaceChildren(i,x);}
}
document.onclick=e=>{const a=e.target.closest('a');if(!a) return;e.preventDefault();ask('ui/open-link',{url:a.href}).catch(()=>window.open(a.href,'_blank','noopener'));};
</script>
<script>
@@ORB@@</script>
</body>
</html>
'''
def write():
    with open('orb.js', 'w', encoding='utf-8') as f: f.write(SCRIPT)
    # orb.js is cached for a year, so the homepage has to ask for this version of it.
    h = open('index.html', encoding='utf-8').read(); n = re.sub(r'/orb\.js\?v=\w+', '/orb.js?v=' + VER, h)
    if n != h: open('index.html', 'w', encoding='utf-8').write(n)
    # For the player on the homepage: one small file a year, [colors, top line, facts, most like it] by date, in the same words as the show pages.
    os.makedirs('orb', exist_ok=True); by = {}
    for k, o in orbs().items(): by.setdefault(k[:4], {})[k] = [o['colors'], line(k), facts(o), *([twin(k)] if twin(k) else [])]
    for y, v in by.items():
        with open(f'orb/{y}.json', 'w', encoding='utf-8') as f: json.dump(v, f, ensure_ascii=False, separators=(',', ':'))
    # For the MCP tools feel_show and match_show (functions/_feel.js): the five ranks of every full night with a recording.
    shows = json.load(open('shows.json', encoding='utf-8'))
    json.dump({k: [o['rank'].get(a) for a in READS] for k, o in orbs().items() if k in shows and not o.get('partial')}, open('orb/match.json', 'w', encoding='utf-8'), separators=(',', ':'))
    with open('mcp-orb.html', 'w', encoding='utf-8') as f: f.write(CHAT.replace('@@CSS@@', ORB_CSS).replace('@@ORB@@', SCRIPT.split('\n', 1)[1]))
if __name__ == '__main__': main()
