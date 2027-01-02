#!/usr/bin/env python3
"""Regenerates longest.json: the longest versions of each song, for the MCP tool
longest_versions, /data and mixes. One metadata request per show (~2,000), at the same
pace as build_songs.py (4 workers, 0.25s apart, ~10 min). Don't speed it up.

  python3 build_lengths.py            # fetch what .tracks_cache.json lacks, then write
  python3 build_lengths.py --fetch    # fetch only, so build_tapes.py can put the tracks right first
  python3 build_lengths.py --offline  # rewrite from the caches only

Tapes sometimes put two songs on one track ("Comes a Time", 36 minutes). So a length that
stands out is compared with other recordings of the same night, and dropped if they disagree.

A tape often keeps rolling after a song: on April 29, 1977 a quarter of the "Franklin's Tower" track is tuning. So the longest tracks are
measured on Archive.org's own waveform pictures (one small request each, kept in .wave_cache.json) and the quiet minutes before and after the
music don't count: music() below. Loud crowd noise does still count, and so does everything quiet in the middle.

Output: {"Dark Star": [["1972-08-27", 1889], ...]}, up to 10 per song, longest first. A third value, 1, means the track probably holds the jam
that followed the song as well (the owner's choice, January 2027: keep these and say so).
"""
import json, os, statistics, sys, threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import build_songs as B
from show_fixes import concert

CACHE, OTHERS, WAVES, OUT, KEEP, MAX = '.tracks_cache.json', '.tracks_cache.json.others', '.wave_cache.json', 'longest.json', 10, 60 * 60
B.UA = 'song-length-index/1.0 (4 workers, rate-limited)'

def secs(v):
    p = str(v or '').split(':')
    try: return round(sum(float(x) * 60 ** i for i, x in enumerate(reversed(p))))
    except ValueError: return 0

def load(p): return json.load(open(p)) if os.path.exists(p) else {}

def fetch(shows, cache=CACHE):
    """key -> [id, [[title, seconds], ...], files], every track in the recording as the player shows it (build_tapes.py), and its MP3s. Keys are dates."""
    import build_tapes, time, urllib.request
    c = load(cache)
    todo = [d for d in sorted(shows) if c.get(d, [''])[0] != shows[d]['id']]
    lock, n, bad = threading.Lock(), [0], []
    def save():
        with open(cache + '.tmp', 'w') as f: json.dump(c, f)
        os.replace(cache + '.tmp', cache)
    def work(d):
        if len(bad) > 40: return                      # throttled or down: stop asking
        for t in range(B.RETRIES):
            B._wait()
            try:
                q = urllib.request.Request('https://archive.org/metadata/' + shows[d]['id'], headers={'User-Agent': B.UA})
                m = json.load(urllib.request.urlopen(q, timeout=B.TIMEOUT)); break
            except Exception as e:
                time.sleep((5 if getattr(e, 'code', 0) in (429, 503) else 2) * 2 ** t)
        else:
            bad.append(d); return
        by = {f['name']: f.get('title') or '' for f in m.get('files') or [] if f.get('name')}
        files = [[f['name'], f.get('track') or '', f.get('title') or '', by.get(f.get('original'), ''), secs(f.get('length'))] for f in m.get('files') or [] if f.get('name', '').lower().endswith('.mp3')]
        with lock:
            c[d] = [shows[d]['id'], build_tapes.rows(shows[d]['id'], files), files]; n[0] += 1
            if n[0] % 100 == 0: save(); print(f'  {n[0]}/{len(todo)}', flush=True)
    with ThreadPoolExecutor(B.WORKERS) as ex: list(ex.map(work, todo))
    save(); print(f'fetched {n[0]}, failed {len(bad)}', flush=True)
    return c

def music(h, s):
    """(start, end) of the music in seconds. h is the height of the waveform picture in each of its columns, s the track's length. Checked by eye on 200 tracks, January 2027."""
    n = len(h); k = max(4, round(n * 8 / s)); ps = [0]                        # 8-second windows
    for x in h: ps.append(ps[-1] + x)
    roll = [ps[i + k] - ps[i] for i in range(n - k + 1)]; lim = .3 * sorted(roll)[int(len(roll) * .7)]
    on = [i for i, x in enumerate(roll) if x > lim]; runs = []; a = p = on[0]
    for i in on[1:] + [n * 2]:
        if i > p + 1: runs.append((a, p)); a = i
        p = i
    big = [r for r in runs if r[1] - r[0] >= n * 20 / s] or [max(runs, key=lambda r: r[1] - r[0])]      # a shout or a loud string being tuned is no song
    short, far = lambda r: (r[1] - r[0] + k) * s / n < 45, lambda a, b: (b[0] - a[1]) * s / n > 90      # nor is a burst of noise minutes away from it
    while len(big) > 1 and short(big[-1]) and far(big[-2], big[-1]): big.pop()
    while len(big) > 1 and short(big[0]) and far(big[0], big[1]): big.pop(0)
    return big[0][0] / n * s, min(n, big[-1][1] + k) / n * s

def measured(c, waves):
    """date -> {track length: seconds of it that are music}, for every track we have a picture of"""
    out = defaultdict(dict); day = {v[0]: d for d, v in c.items()}; secs_ = {v[0]: {f[0]: f[4] for f in v[2]} for v in c.values()}
    for key, h in waves.items():
        i, f = key.split('/', 1); s = secs_.get(i, {}).get(f)
        if h and s: a, b = music(bytes.fromhex(h), s); out[day[i]][s] = round(b - a)
    return out

def look(c, todo, waves):
    """Fetch the waveform pictures of todo, [(id, file), ...], at the usual pace. Archive.org answers 503 for a picture it doesn't have, so there is one retry and no more."""
    import build_shape as H, time, urllib.parse, urllib.request
    lock, n, bad = threading.Lock(), [0], []
    def save():
        with open(WAVES + '.tmp', 'w') as f: json.dump(waves, f)
        os.replace(WAVES + '.tmp', WAVES)
    def work(x):
        u = f'https://archive.org/download/{x[0]}/' + urllib.parse.quote(x[1].rsplit('.', 1)[0] + '.png'); h = None
        for t in range(2):
            B._wait()
            try: h = bytes(H.heights(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': B.UA}), timeout=25).read())[0]).hex(); break
            except Exception as e:
                if getattr(e, 'code', 0) in (401, 403, 404): h = ''; break
                time.sleep(4)
        with lock:
            n[0] += 1
            if h is None: bad.append(x)
            else: waves['/'.join(x)] = h
            if n[0] % 50 == 0: save(); print(f'  {n[0]}/{len(todo)} pictures', flush=True)
    with ThreadPoolExecutor(B.WORKERS) as ex: list(ex.map(work, todo))
    save(); return bad

def measure(c, fetch_=True):
    """Measure the top of every song's list, and each night's longest song (build_orbs.py shows it), until both stop changing."""
    import build_tapes as T
    waves, gone = load(WAVES), set(); names = {d: [(f, s) for f, _, s in T.tracks(v[2], T.FIX.get(v[0]))] for d, v in c.items()}
    while fetch_:
        m = measured(c, waves); best = lengths(c, m); want = {(d, s) for v in best.values() for d, s in sorted(v.items(), key=lambda x: -x[1])[:KEEP + 2]}
        night = {}
        for v in best.values():
            for d, s in v.items(): night[d] = max(s, night.get(d, 0))
        back = {d: {b: a for a, b in x.items()} for d, x in m.items()}; todo = []
        for d, s in want | set(night.items()):
            f = next((f for f, x in names[d] if x == back.get(d, {}).get(s, s)), None); key = (c[d][0], f)
            if f and '/'.join(key) not in waves and key not in gone: todo.append(key)
        if not todo: break
        print(len(todo), 'pictures to fetch', flush=True); gone |= set(look(c, sorted(todo), waves))
    return measured(c, waves)

NOT_SONGS = {'Drums', 'Space', 'Drumz', 'Drums/Space', 'Announcements', 'Stage Banter', 'Crowd/tuning', 'Yellow Dog Story'}

# Real, though the other tapes split them around the drums, are cut, or leave them out.
# Two songs on one track that the comparison can't see: the other tapes name both ("I Ain't Superstitious -> Down in the Bottom").
WRONG = {("I Ain't Superstitious", '1985-06-28')}
REAL = {('Dark Star', '1972-05-11'), ('The Other One', '1972-09-17'), ('The Other One', '1972-09-03'),
        ('Caution Jam', '1969-03-02'), ('Turn On Your Love Light', '1970-01-23'), ('In the Midnight Hour', '1967-09-03')}

def lengths(c, m={}):
    """song -> {key: longest single-song track, in seconds of music where it was measured}"""
    songs = json.load(open('songs.json')); known = {B._norm(k): k for k in songs['s']}
    best = defaultdict(dict)
    for d, (_, rows, *_f) in c.items():
        for title, s in rows:
            n = B.clean_name(title)
            # One song per track only: "Dark Star > St. Stephen" says nothing about either.
            k = known.get(B._norm(n))
            if '>' in n or not k or B.not_theirs(k, d[:10]) or not 60 < s < MAX or k in NOT_SONGS: continue
            s = m.get(d, {}).get(s, s); best[k][d] = max(s, best[k].get(d, 0))
    return best

def totals(c):
    """song -> {key: seconds of every track of it added up}: some tapes split one version into parts."""
    known = {B._norm(k): k for k in json.load(open('songs.json'))['s']}; out = defaultdict(Counter)
    for d, (_, rows, *_f) in c.items():
        for p in {(t, s) for t, s in rows}:
            k = known.get(B._norm(B.clean_name(p[0].rstrip(' >-*'))))
            if k: out[k][d] += p[1] or 0
    return out

def suspects(best):
    """(song, date) that could reach the list and stands out from the song's usual length."""
    out = set()
    for k, v in best.items():
        top = sorted(v.items(), key=lambda x: -x[1])[:KEEP + 5]
        m = statistics.median(v.values())
        for i, (d, s) in enumerate(top):
            if s > 1.8 * m or (i + 1 < len(top) and s > 1.2 * top[i + 1][1]): out.add((k, d))
    return out

def other_tapes(dates, shows, n=3):
    """The n most downloaded other recordings of each night: {"date/id": {"id": ...}}"""
    import build_shows as A
    A.USER_AGENT = B.UA; by = defaultdict(list)
    for it in A.load_items():
        d = A.parse_date(it.get('date'))
        if d in dates and it['identifier'] != shows[d]['id'] and not A.has_bogus_date(it): by[d].append(it)
    pick = lambda v: sorted(v, key=lambda i: -int(i.get('downloads') or 0))[:n]
    return {f"{d}/{i['identifier']}": {'id': i['identifier']} for d, v in by.items() for i in pick(v)}

def with_jam(song, d, s, best, c, raw={}):
    """Did the setlist go from this song into a jam that has no track of its own, and is the track long for the song? Then the jam is probably in the length."""
    import setlist_pages as L
    if not raw: raw.update(L.load())
    if s < 1.3 * statistics.median(best[song].values()): return False
    have = {B._norm(x) for t, _ in c[d][1] for x in B.titles([t], d) + [p for p in B.clean_name(t).split(' > ')]}; q = [L.bare(x) for v in raw.get(d, []) for t in v['sets'] for x in t['songs']]
    return any(a == song and b in q[i + 1:i + 2] and B._norm(b) not in have and ('Jam' in b or b.startswith('Caution')) for i, a in enumerate(q) for b in q[i + 1:i + 2])

def write(c, others, m):
    best, raw = lengths(c, m), lengths(c); sus = suspects(best) | suspects(raw); oth = totals(others); dropped = []
    for k, d in sorted(sus - REAL - WRONG):
        s = best[k][d]; seen = [x for q, x in oth.get(k, {}).items() if q.startswith(d) and q != f'{d}/{c[d][0]}']
        # Most other tapes have it much shorter (one may be a copy with the same mistake). With none to ask, drop only a wild outlier.
        rest = sorted((x for q, x in raw[k].items() if q != d), reverse=True)
        if (seen and statistics.median(seen) < .85 * s) or (not seen and rest and s > 1.3 * rest[0]):
            dropped.append((k, d, s, max(seen, default=0)))
    for k, d in WRONG | {x[:2] for x in dropped}: best[k].pop(d, None)
    out = {k: [[*x, 1] if with_jam(k, *x, best, c) else list(x) for x in sorted(v.items(), key=lambda x: (-x[1], x[0]))[:KEEP]] for k, v in sorted(best.items()) if v}
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(sus)} checked against other tapes, {len(dropped)} dropped')
    for k, d, s, o in dropped: print(f'  {k} {d} {s // 60}:{s % 60:02d} (others: {o // 60}:{o % 60:02d})')
    print(f'{len(out)} songs -> {OUT}, {os.path.getsize(OUT) // 1024} KB')

if __name__ == '__main__':
    S = json.load(open('shows.json')); off = '--offline' in sys.argv
    C = {d: v for d, v in (load(CACHE) if off else fetch(S)).items() if d in S and concert(d, S[d])}
    if '--fetch' in sys.argv: sys.exit()
    M = measure(C, not off)
    if off: O = load(OTHERS)
    else: O = fetch(other_tapes({d for _, d in suspects(lengths(C, M)) | suspects(lengths(C))}, S), OTHERS)
    write(C, O, M)
