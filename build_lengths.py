#!/usr/bin/env python3
"""Regenerates longest.json: the longest versions of each song, for the MCP tool
longest_versions, /data and mixes. One metadata request per show (~2,000), at the same
pace as build_songs.py (4 workers, 0.25s apart, ~10 min). Don't speed it up.

  python3 build_lengths.py            # fetch what .tracks_cache.json lacks, then write
  python3 build_lengths.py --offline  # rewrite from the cache only

Output: {"Dark Star": [["1972-08-27", 1889], ...]}, up to 10 per song, longest first.
"""
import json, os, re, sys, threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import build_songs as B

CACHE, OUT, KEEP, MAX = '.tracks_cache.json', 'longest.json', 10, 60 * 60
B.UA = 'song-length-index/1.0 (4 workers, rate-limited)'

def secs(v):
    p = str(v or '').split(':')
    try: return round(sum(float(x) * 60 ** i for i, x in enumerate(reversed(p))))
    except ValueError: return 0

def fetch(shows):
    """date -> [id, [[title, seconds], ...]], every MP3 in the recording."""
    import time, urllib.error, urllib.request
    c = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    todo = [d for d in sorted(shows) if c.get(d, [''])[0] != shows[d]['id']]
    lock, n, bad = threading.Lock(), [0], []
    def save():
        with open(CACHE + '.tmp', 'w') as f: json.dump(c, f)
        os.replace(CACHE + '.tmp', CACHE)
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
        rows = [[f.get('title') or f['name'], secs(f.get('length'))] for f in m.get('files') or [] if f.get('name', '').lower().endswith('.mp3')]
        with lock:
            c[d] = [shows[d]['id'], rows]; n[0] += 1
            if n[0] % 100 == 0: save(); print(f'  {n[0]}/{len(todo)}', flush=True)
    with ThreadPoolExecutor(B.WORKERS) as ex: list(ex.map(work, todo))
    save(); print(f'fetched {n[0]}, failed {len(bad)}', flush=True)
    return c

def write(c, shows):
    songs = json.load(open('songs.json')); known = {B._norm(k): k for k in songs['s']}
    best = defaultdict(dict)
    for d, (_, rows) in c.items():
        if d not in shows: continue
        for title, s in rows:
            n = B.clean_name(title)
            # One song per track only: "Dark Star > St. Stephen" says nothing about either.
            k = known.get(B._norm(n))
            if '>' in n or not k or not 60 < s < MAX or k in ('Drums', 'Space'): continue
            best[k][d] = max(s, best[k].get(d, 0))
    out = {k: [list(x) for x in sorted(v.items(), key=lambda x: (-x[1], x[0]))[:KEEP]] for k, v in sorted(best.items())}
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(out)} songs -> {OUT}, {os.path.getsize(OUT) // 1024} KB')

if __name__ == '__main__':
    S = json.load(open('shows.json'))
    write(json.load(open(CACHE)) if '--offline' in sys.argv else fetch(S), S)
