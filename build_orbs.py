"""
build_orbs.py: one orb for every show. Writes orbs.json; build_pages.py draws it on the show and year pages. Run it after changing setlists/.

Five numbers a show, each ranked against the 30 shows before and the 30 after it, so every color is used equally often and no era is all one color:
  songs     how many songs they played
  stretch   minutes a song, from the tape (.tracks_cache.json, written by build_lengths.py; without it the numbers already in orbs.json are kept)
  flow      share of songs that ran straight into the next
  rare      how long since they last played these songs, in shows (average of the logs)
  surprise  how hard the setlist was to guess, in bits a song, for a tally that knows only the shows before it
Measured, never a mood we claim. Every show gets an orb. With no full setlist the songs are read from the labels on the tape ('from': 'tape'),
stage talk left out, and these partial nights ('partial': 1) are ranked against each other:
next to full concerts they would all be violet. They never move another night's colors. What can't be known is left out and the page
says so: one missing number takes the middle of the others, and with more missing the known colors repeat.
"""
import bisect, collections as C, hashlib, json, math, os, re, statistics as st
import setlist_pages as S
READS, HALF, TRUST, INSET, FIRST, NEAR = ['songs', 'stretch', 'flow', 'rare', 'surprise'], 60, 6, .7, 60, 30
kind = lambda name, i: 'E' if 'ncore' in name else '1' if i == 0 else '2'

TALK = re.compile(r'interview|talking|\braps?\b|banter|tuning|announce|introduc|discussion|commercial|crowd|wife shows', re.I)
def from_tape(tracks, day, known):
    """Songs (matched to setlist names where possible), minutes a song, and how much ran together, from a tape's own labels."""
    from build_songs import titles
    t = [(n, s) for n, s in tracks if not TALK.search(n)] or tracks; v = [s for _, s in t if s and s > 90] or [s for _, s in t if s]
    names = titles([n for n, _ in t], day); seg = sum('>' in n for n, _ in t)
    return {'n': len(names) or len(t), 'named': bool(names), 'songs': [s for s in names if S.bare(s) in known], 'stretch': round(sum(v) / len(v) / 60, 2) if v else None, 'flow': round(min(1, seg / max(1, len(names))), 3) if seg else None}

def surprise(N, tapes):
    """Average bits a song for each show: counts fading by half every 60 shows of what follows what, what fits the set, and how often songs were being repeated."""
    dec = .5 ** (1 / HALF); U, P, B, last = C.Counter(), C.defaultdict(C.Counter), C.defaultdict(C.Counter), {}; sn, en, out = [0.] * 4, [0.] * 4, {}
    k = -1     # tapes are scored with what was known that night, and never counted
    for d, real, sets in sorted([(d, 1, x) for d, x in N] + [(d, 0, [{'name': 'Set 1', 'songs': x['songs']}]) for d, x in tapes.items()], key=lambda x: x[:2]):
        k += 1; ev, tonight, tot, bits = [], set(), sum(U.values()), []; mul = [(a + 2) / (b + 2) for a, b in zip(sn, en)]; ob, ex = [0.] * 4, [0.] * 4
        for i, t in enumerate(sets):
            kd = kind(t['name'], i); p = '^' + kd; pk = P[kd]; pt = sum(pk.values())
            for q in map(S.bare, t['songs']):
                if k >= FIRST:
                    b = B[p]; bt = sum(b.values()); l = bt / (bt + TRUST); T = hit = 0.
                    for z, c in U.items():
                        g = 0 if z in tonight else k - last[z]; w = l * (b[z] / bt if bt else 0) + (1 - l) * (INSET * (pk[z] / pt if pt else 0) + (1 - INSET) * c / tot)
                        if g < 4:
                            ex[g] += w; w *= mul[g]
                            if z == q: ob[g] += 1
                        T += w
                        if z == q: hit = w
                    bits.append(-math.log2(.98 * hit / T + .02 / (len(U) + 50)))
                tonight.add(q); ev.append((p, kd, q)); p = q
        if not real:
            k -= 1
            if bits: out[d, 'tape'] = st.mean(bits)
            continue
        for c in [U, *P.values(), *B.values()]:
            for z in list(c):
                c[z] *= dec
                if c[z] < 1e-4: del c[z]
        for p, kd, q in ev: U[q] += 1; P[kd][q] += 1; B[p][q] += 1; last[q] = k
        sn = [a * dec + b for a, b in zip(sn, ob)]; en = [a * dec + b for a, b in zip(en, ex)]
        if len(bits) >= 5: out[d] = st.mean(bits)
    return out

def main():
    raw = S.load(); days = {}
    for d in sorted(raw):
        sets = [t for x in raw[d] for t in x['sets'] if t['songs']]
        if sets: days[d] = sets
    N = list(days.items()); last, R, X = {}, {}, {}
    try: old = json.load(open('orbs.json', encoding='utf-8'))['shows']
    except (OSError, ValueError): old = {}
    T = json.load(open('.tracks_cache.json')) if os.path.exists('.tracks_cache.json') else None
    full = lambda d: sum(S.bare(s) != S.UNKNOWN for t in days.get(d, []) for s in t['songs'])
    known = {S.bare(s) for x in days.values() for t in x for s in t['songs']}; shows = json.load(open('shows.json'))
    tapes = {d: from_tape(T[d][1], d, known) for d in shows if full(d) < 5 and T.get(d)} if T else {}; sur = surprise(N, tapes); todo = sorted(tapes)
    def tape(d, k):
        x = tapes[d]; r = {'songs': x['n'], 'stretch': x['stretch'], 'flow': x['flow']}
        if x['songs'] and k >= FIRST: r['rare'] = round(st.mean(math.log2(min(400, k - last.get(S.bare(s), k - 400))) for s in x['songs']), 2); r['surprise'] = round(sur[d, 'tape'], 2)
        X[d] = {a: b for a, b in r.items() if b is not None}
    for k, (d, sets) in enumerate(N):
        while todo and todo[0] <= d: tape(todo.pop(0), k)
        q = [s for t in sets for s in t['songs'] if S.bare(s) != S.UNKNOWN]; r = {}
        if len(q) >= 5:
            r = {'songs': len(q), 'flow': round(sum(s.endswith(' >') for s in q) / len(q), 3), 'rare': round(st.mean(math.log2(min(400, k - last.get(S.bare(s), k - 400))) for s in q), 2) if k >= FIRST else None, 'surprise': round(sur[d], 2) if d in sur else None}
            if T is None: r['stretch'] = old.get(d, {}).get('numbers', {}).get('stretch')
            elif d in T and T[d]:
                v = [s for _, s in T[d][1] if s and s > 90]; r['stretch'] = round(sum(v) / len(v) / 60, 2) if len(v) >= 5 else None
        for s in q: last[S.bare(s)] = k
        r = {a: b for a, b in r.items() if b is not None}
        if len(r) >= 4: R[d] = r
        elif r and d in shows: X[d] = r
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
        have = list(r.values()); gaps = iter(range(5)); return [r[a] if a in r else st.median(have) if len(have) > 3 else have[next(gaps) % len(have)] for a in READS]
    from build_remembers import color
    out = {d: {'numbers': {a: R[d][a] for a in READS if a in R[d]}, 'rank': {a: round(rank[d][a] * 100) for a in READS if a in R[d]},
               'colors': [color(t) for t in five(rank[d])], **({'from': 'tape', **({'unnamed': 1} if (old[d].get('unnamed') if T is None else not tapes[d]['named']) else {})} if d in tapes else {}), **({'partial': 1} if d in part else {})} for d in R}
    json.dump({'what': 'One orb for every Grateful Dead show: five measured numbers and the five colors they make.', 'numbers': {'songs': 'songs played', 'stretch': 'minutes a song, on the tape', 'flow': 'share of songs that ran straight into the next', 'rare': 'how long since these songs were last played: average of log2(shows)', 'surprise': 'bits a song: how hard the setlist was to guess from the shows before it'},
               'rank': '0 to 100 against the 30 shows before and the 30 after, or, where partial is set, against the other nights we only know in part (from: tape means read from the tape, with no full setlist). Colors run from violet (lowest) through blue, green and orange to pink (highest), in the order of numbers.', 'license': 'https://creativecommons.org/licenses/by/4.0/', 'shows': out}, open('orbs.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(out)} orbs')

# drawing ------------------------------------------------------------------------------------------------------------------------------
LOW = ['only a few songs', 'short, tight songs', 'songs that stood on their own', 'songs fresh from the last few nights', 'a setlist that kept to the pattern']
HIGH = ['a lot of songs', 'long, stretched-out songs', 'songs that ran together', 'songs they had been saving', 'a setlist full of surprises']
_O = {}
def orbs():
    if not _O: _O.update(json.load(open('orbs.json', encoding='utf-8'))['shows'])
    return _O

def line(o):
    tape = ' We have no full setlist, so this is read from the tape.' if o.get('from') else ''; by = 'Next to the other nights we only know in part' if o.get('partial') else 'Next to the shows around it'
    if tape and (o.get('unnamed') or o['numbers']['songs'] < 3): return 'We only have a piece of this night, so its orb comes from that piece.'
    far = sorted(((abs(v - 50), READS.index(a), v) for a, v in o['rank'].items() if not (tape and a == 'songs')), key=lambda x: (-x[0], x[1])); far = [(LOW if v < 50 else HIGH)[i] for d, i, v in far if d >= 25][:2]
    return f'{by}: {" and ".join(far)}.{tape}' if far else f'{by}, an even-keeled night.{tape}'

def facts(o):
    n = o['numbers']; w = ('track' if o.get('unnamed') else 'song') + 's' * (n['songs'] != 1) + (' on the tape' if o.get('from') else '')
    ago = 2 ** n['rare'] if 'rare' in n else 0; odds = 2 ** n['surprise'] if 'surprise' in n else 0
    return [f'{n["songs"]} {w}', f'{n["stretch"]:.1f} minutes a song' if 'stretch' in n else 'song length not known', f'{n["flow"] * 100:.0f}% ran into the next' if 'flow' in n else 'not known if songs ran together',
            f'songs last played about {max(2, round(ago))} shows before' if 'rare' in n else 'song history not known', f'about 1 in {max(2, round(odds))} to guess each song' if 'surprise' in n else 'surprise not known']

def html(k, label):
    o = orbs().get(k)
    if not o: return ''
    c = o['colors']; v = ';'.join(f'--o{i}:{x}' for i, x in enumerate(c))
    return (STYLE + f'<div class="ring" id="ring" data-c="{",".join(c)}" style="{v}"><canvas id="cv" aria-hidden="true"></canvas><div><b>{label}</b></div></div>'
            f'<p class="orbl">{line(o)}</p><details class="orbd"><summary>What the colors mean</summary><div class="keyc">' + ''.join(f'<span><i style="background:{x}"></i>{t}</span>' for x, t in zip(c, facts(o))) + '</div><p>Every show has its own orb, and no two are alike. Each color is one number from this night, set against ' + ('the other nights we only know in part. What we don’t know borrows a color from what we do.' if o.get('partial') else 'the 30 shows before and the 30 after.') + ' Violet and blue are low, green is the middle, orange and pink are high. They are measured. The mood is yours. Push it around.</p></details>'
            f'<script src="/orb.js?v={VER}" defer></script>')

def dot(k):
    o = orbs().get(k)
    return f'<i class="orb" style="--g:{",".join(o["colors"] + o["colors"][:1])}"></i>' if o else '<i class="orb none"></i>'

DOT_CSS = '<style>.shows .orb{display:inline-block;width:22px;height:22px;border-radius:50%;margin-right:9px;vertical-align:-6px;background:radial-gradient(circle at 32% 26%,#fffc,#fff0 34%),radial-gradient(circle,#0000 52%,#0005),conic-gradient(var(--g))}.shows .orb.none{background:none;border:1px dashed var(--dim);box-sizing:border-box}</style>'

from build_remembers import ORB, ORB_CSS
SCRIPT = ("// Written by build_orbs.py from ORB in build_remembers.py. The orb on every show page: push it.\n{const $=i=>document.getElementById(i), calm=matchMedia('(prefers-reduced-motion: reduce)').matches, hex=h=>[1,3,5].map(k=>parseInt(h.slice(k,k+2),16)/255);\n"
          "let E=.55, level=.55, want=$('ring').dataset.c.split(','), flow=.15, draw=()=>{};\n" + ORB + 'window.setOrb=c=>{want=c;draw();};\n}\n')
VER = hashlib.sha1(SCRIPT.encode()).hexdigest()[:8]
STYLE = '<style>' + ORB_CSS + '.ring{max-width:min(300px,74vw);margin-top:2px}.ring canvas{touch-action:pan-y}.ring b{font-size:clamp(24px,7.4vw,32px)}.orbl{text-align:center;font-weight:600;color:var(--ink);margin:0 auto 8px;max-width:30em}.keyc{display:flex;flex-wrap:wrap;gap:5px 14px;justify-content:center;font-size:14px;margin:8px 0}.keyc i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:6px;vertical-align:-1px}.orbd{text-align:center;font-size:14px;margin:4px 0 14px}.orbd summary{cursor:pointer;color:var(--c)}.orbd p{text-align:left}</style>'
def write():
    with open('orb.js', 'w', encoding='utf-8') as f: f.write(SCRIPT)
    # orb.js is cached for a year, so the homepage has to ask for this version of it.
    h = open('index.html', encoding='utf-8').read(); n = re.sub(r'/orb\.js\?v=\w+', '/orb.js?v=' + VER, h)
    if n != h: open('index.html', 'w', encoding='utf-8').write(n)
    # For the player on the homepage: one small file a year, [colors, line, facts] by date, in the same words as the show pages.
    os.makedirs('orb', exist_ok=True); by = {}
    for k, o in orbs().items(): by.setdefault(k[:4], {})[k] = [o['colors'], line(o), facts(o)]
    for y, v in by.items():
        with open(f'orb/{y}.json', 'w', encoding='utf-8') as f: json.dump(v, f, ensure_ascii=False, separators=(',', ':'))
if __name__ == '__main__': main()
