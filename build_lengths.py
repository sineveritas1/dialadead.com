#!/usr/bin/env python3
"""Regenerates longest.json: the longest versions of each song, for the MCP tool
longest_versions, /data and mixes. One metadata request per show (~2,000), at the same
pace as build_songs.py (4 workers, 0.25s apart, ~10 min). Don't speed it up.

  python3 build_lengths.py            # fetch what .tracks_cache.json lacks, then write
  python3 build_lengths.py --fetch    # fetch only, so build_tapes.py can put the tracks right first
  python3 build_lengths.py --offline  # rewrite from the caches only

Tapes sometimes put two songs on one track ("Comes a Time", 36 minutes). So a length that
stands out is compared with other recordings of the same night, and dropped if they disagree.

Output: {"Dark Star": [["1972-08-27", 1889], ...]}, up to 10 per song, longest first. A third value, 1, means the track probably holds the jam
that followed the song as well (the owner's choice, January 2027: keep these and say so).
"""
import json, os, statistics, sys, threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import build_songs as B
from show_fixes import concert

CACHE, OTHERS, OUT, KEEP, MAX = '.tracks_cache.json', '.tracks_cache.json.others', 'longest.json', 10, 60 * 60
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

NOT_SONGS = {'Drums', 'Space', 'Drumz', 'Drums/Space', 'Announcements', 'Stage Banter', 'Crowd/tuning', 'Yellow Dog Story'}

# Real, though the other tapes split them around the drums, are cut, or leave them out.
REAL = {('Dark Star', '1972-05-11'), ('The Other One', '1972-09-17'), ('The Other One', '1972-09-03'),
        ('Caution Jam', '1969-03-02'), ('Turn On Your Love Light', '1970-01-23'), ('In the Midnight Hour', '1967-09-03')}

def lengths(c):
    """song -> {key: longest single-song track, in seconds}"""
    songs = json.load(open('songs.json')); known = {B._norm(k): k for k in songs['s']}
    best = defaultdict(dict)
    for d, (_, rows, *_f) in c.items():
        for title, s in rows:
            n = B.clean_name(title)
            # One song per track only: "Dark Star > St. Stephen" says nothing about either.
            k = known.get(B._norm(n))
            if '>' in n or not k or B.not_theirs(k, d[:10]) or not 60 < s < MAX or k in NOT_SONGS: continue
            best[k][d] = max(s, best[k].get(d, 0))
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

def write(c, others):
    best = lengths(c); sus = suspects(best); oth = totals(others); dropped = []
    for k, d in sorted(sus - REAL):
        s = best[k][d]; seen = [x for q, x in oth.get(k, {}).items() if q.startswith(d) and q != f'{d}/{c[d][0]}']
        # Most other tapes have it much shorter (one may be a copy with the same mistake). With none to ask, drop only a wild outlier.
        rest = sorted((x for q, x in best[k].items() if q != d), reverse=True)
        if (seen and statistics.median(seen) < .85 * s) or (not seen and rest and s > 1.3 * rest[0]):
            dropped.append((k, d, s, max(seen, default=0)))
    for k, d, _, _ in dropped: del best[k][d]
    out = {k: [[*x, 1] if with_jam(k, *x, best, c) else list(x) for x in sorted(v.items(), key=lambda x: (-x[1], x[0]))[:KEEP]] for k, v in sorted(best.items()) if v}
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(sus)} checked against other tapes, {len(dropped)} dropped')
    for k, d, s, o in dropped: print(f'  {k} {d} {s // 60}:{s % 60:02d} (others: {o // 60}:{o % 60:02d})')
    print(f'{len(out)} songs -> {OUT}, {os.path.getsize(OUT) // 1024} KB')

if __name__ == '__main__':
    S = json.load(open('shows.json')); off = '--offline' in sys.argv
    C = {d: v for d, v in (load(CACHE) if off else fetch(S)).items() if d in S and concert(d, S[d])}
    if '--fetch' in sys.argv: sys.exit()
    if off: O = load(OTHERS)
    else: O = fetch(other_tapes({d for _, d in suspects(lengths(C))}, S), OTHERS)
    write(C, O)
