#!/usr/bin/env python3
"""
build_songs.py — build songs.json, a song-title -> show-dates index.

Why this exists: the archive search could only match venue, city and date,
because shows.json holds no track information. Searching by song needs the
tracklist of every show, and that is one metadata request per show.

It is therefore SLOW ON PURPOSE. 4 workers with 0.25s between request starts,
same pacing as audit_shows.py: archive.org rate-limits clients that go faster,
and a limited IP breaks the live site for whoever is on that connection (see
CLAUDE.md). ~2,000 shows takes roughly 10 minutes. Don't "speed it up".

Output is deliberately compact, because the browser downloads it:
    {"d": ["1965-11-03", ...],            # every date, once
     "s": {"Althea": "1f,2a,3b", ...}}    # song -> base36 indices into d

Usage:
    python3 build_songs.py                 # build songs.json
    python3 build_songs.py --limit 50      # spot-check on 50 shows
    python3 build_songs.py --offline       # rebuild from .tracks_cache.json, no requests
"""
import argparse, json, re, sys, threading, time, urllib.error, urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

SHOWS_FILE, OUT_FILE = 'shows.json', 'songs.json'
WORKERS, INTERVAL, TIMEOUT, RETRIES = 4, 0.25, 20, 4
UA = 'dialadead-songs/1.0 (+https://dialadead.com; hello@neondeadhead.com)'

_lock = threading.Lock(); _next = [0.0]
def _wait():
    with _lock:
        start = max(time.monotonic(), _next[0]); _next[0] = start + INTERVAL
    d = start - time.monotonic()
    if d > 0: time.sleep(d)

# ── cleanName(), ported from index.html so indexed titles match the setlist ──
_norm = lambda x: re.sub(r'[^a-z0-9]', '', x.lower().replace('&', 'and'))
def canon_table():
    """The SONG_CANON table in index.html, so there is one list of spellings to keep."""
    t = re.search(r'const SONG_CANON=.*?`\n(.*?)\n`', open('index.html', encoding='utf-8').read(), re.S).group(1)
    out = {}
    for line in t.split('\n'):
        name, _, alts = line.partition('=')
        for x in [name] + [a for a in alts.split('|') if a]:
            assert out.setdefault(_norm(x), name) == name, f'{x!r} is listed under two songs'
    return out
CANON = canon_table()
def canon(s):
    s = re.sub(r'^(e\d?|encore)\s*:\s*', '', s, flags=re.I)
    if '>' in s: return s   # "X > Jam" is two things
    return CANON.get(_norm(s)) or CANON.get(_norm(NOTE.sub(lambda m: m[0][0] if m[0][0].isalpha() else '', s))) or s
NOTE = re.compile(r'(?:\s*(?:\((?:\d+|cut|fades?(?: out)?|static|e|encore|tape|declicked|bad mix|\s?badly cut|cont|with janis joplin|\d+:\d+|\d+ beats)\)|/\d?)|[a-z]\d\d)$', re.I)   # "Casey Jones (cut)", "Viola Lee Blues01"

I = re.I
def clean_name(raw):
    if not raw: return '—'
    s = raw
    s = re.sub(r'\.(mp3|flac|shn|ogg|wav)$', '', s, flags=I)
    s = re.sub(r'[._](64|128|192|256|320)k?b?$', '', s, flags=I)
    s = re.sub(r'_vbr$', '', s, flags=I)
    s = re.sub(r'(\.(sbeok|shnf|shntool|shn|flac\d*|md5|st5|sbd|aud|matrix|vbr))+$', '', s, flags=I)
    s = re.sub(r'^gd\d{2,4}[.\-]\d{2}[.\-]\d{2}(\.[a-z0-9]+)*[\s._\-]*(d\d+)?(s\d+)?t\d+[._\-\s]*', '', s, flags=I)
    s = re.sub(r'^gd[\s._-]*\d{2,4}[.\-\s_]?\d{2}[.\-\s_]?\d{2}[\s._\-]*(?:(?:[ds]\d+)?t?\d{1,3})?[\s._\-]*', '', s, flags=I)
    s = re.sub(r'^grateful[\s._-]*dead[\s\d._-]*(s\d+)?(t\d+)?[\s._-]*(?=[a-zA-Z])', '', s, flags=I)
    s = re.sub(r'^grateful[\s._-]*dead[\s\d._-]+', '', s, flags=I)
    s = re.sub(r'^\.?(d\d+)?(s\d+)?t\d+[._\-\s]*', '', s, flags=I)
    s = re.sub(r'^\d{1,3}[._\-\s]+', '', s)
    s = re.sub(r'(\S)\s*(?:[\[{][^\]}]*[\]}]|\*+\s*\([^)]*\))(?=\s*(?:-?>\s*)?$)', r'\1', s, count=1)
    s = re.sub(r'\b(sbeok|shnf|shntool|shn|flac\d*|sbd|aud|matrix|remaster(ed)?|stereo|mono|set\d+|disc\d+|d\d+)\b', '', s, flags=I)
    s = re.sub(r'(/)?\b\d{4,}\b', lambda m: m[0] if m[1] else ' ', s)
    s = re.sub(r'\(\s*\)', '', s)
    s = re.sub(r'\s*->\s*', ' > ', s)
    s = re.sub(r'[._\-]+', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'^[^a-zA-Z0-9(]+|[^a-zA-Z0-9\'")]+$', '', s).strip()
    if s and not re.search(r'\s', s) and re.search(r'[a-z][A-Z]', s):
        s = re.sub(r'([a-z])([A-Z])', r'\1 \2', s)
    if s and s == s.lower():
        s = re.sub(r'\b\w', lambda m: m.group(0).upper(), s)
    return canon(s) or '—'

# Rainbow and Cecilia are New Riders songs, 1970-72.
# Not songs: tuning, crowd noise, stage talk, encore markers.
SKIP = re.compile(r'^(\(?(fade|cut)s?\b.*|.*\b(tuning|tunning|tune up|banter|crowd|announcements?|applause|countdown|noodling|soundcheck|sound check|rap)\b.*|'
                  r'(set \d |band |bill graham )?intro(duction)?s?( .*)?|outro|encore( break| call)?|[^a-z]+|rainbow|cecilia|silence|dead air|untitled|unknown|'
                  r'track ?\d*|part \d|jam|instrumental|(stage )?talk(ing)?|bass (&|and) drums? solo|.*\btease|.*\bchant|take a step back|yellow dog story|happy birthday.*|bobs joke|bob.s joke|'
                  r'a mexican story.*|phil . billy|gentlemen, start your engines|jam without jerry|set ?\d*|disc ?\d*|reprise|.*\bsplice\b.*|—|-)$', I)

# On some 1970-71 tapes the opening band, New Riders of the Purple Sage, is on the same recording.
NRPS = {_norm(x) for x in ("All I Ever Wanted", "Connection", "Dirty Business", "Fair Chance to Know", "Glendale Train",
        "Henry", "Honky Tonk Woman", "Honky Tonk Women", "I Don't Know You", "Last Lonely Eagle", "Lodi", "Louisiana Lady",
        "Portland Woman", "Six Days on the Road", "Superman", "Sweet Lovin' One", "Truck Drivin' Man", "Truck Driving Man", "Whatcha Gonna Do", "Watcha Gonna Do", "The Weight")}
def not_theirs(song, day):
    # "Good Times" before 1988 can be either of two songs, so it is left out.
    return (day < '1972' and _norm(song) in NRPS) or (song == 'Let the Good Times Roll' and day < '1988')
# Checked by ear or against other tapes, and missing from the recommended recording's labels.
ADD = {('The Same Thing', '1971-12-31')}

def titles(raws, day):
    """The songs in a recording's track titles, each once. A segue title covers several."""
    out = []
    for raw in raws:
        for part in re.split(r'\s*>\s*', clean_name(raw)):
            part = part.strip()
            for x in (['Drums', 'Space'] if _norm(part) == 'drumsspace' else [part]):
                x = canon(re.sub(r'^s\d t\d+ ', '', x).replace('\\', ''))
                if x and len(x) <= 60 and not SKIP.match(x) and not not_theirs(x, day) and x not in out: out.append(x)
    return out + [s for s, d in ADD if d == day and s not in out]

def tracks_for(identifier, day):
    url = f'https://archive.org/metadata/{identifier}'
    for attempt in range(RETRIES):
        _wait()
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                meta = json.loads(r.read())
            break
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < RETRIES - 1:
                time.sleep(5 * (2 ** attempt)); continue
            return None
        except Exception:
            if attempt < RETRIES - 1:
                time.sleep(2 * (2 ** attempt)); continue
            return None
    else:
        return None
    files = meta.get('files') or []
    mp3s = [f for f in files if f.get('name', '').lower().endswith('.mp3')]
    if not mp3s: return None
    return titles([f.get('title') or f.get('name') for f in mp3s], day)

def b36(n):
    if n == 0: return '0'
    d, out = '0123456789abcdefghijklmnopqrstuvwxyz', ''
    while n: n, r = divmod(n, 36); out = d[r] + out
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--offline', action='store_true', help='use .tracks_cache.json (written by build_lengths.py), no requests')
    args = ap.parse_args()
    cache = json.load(open('.tracks_cache.json')) if args.offline else {}
    shows = json.load(open(SHOWS_FILE))
    dates = sorted(shows)
    if args.limit: dates = dates[:args.limit]
    print(f'Indexing songs for {len(dates)} shows '
          f'(~{len(dates)*INTERVAL/60:.0f} min at {WORKERS} workers / {INTERVAL}s).', flush=True)

    old = defaultdict(list)
    try: j = json.load(open(OUT_FILE))
    except (OSError, ValueError): j = {'d': [], 's': {}}
    for n, v in j['s'].items():
        for x in v.split(','):
            d = j['d'][int(x, 36)]; n2 = canon(n)
            if not SKIP.match(n2) and not not_theirs(n2, d): old[d].append(n2)

    idx, done, failed = defaultdict(list), [0], []
    def work(i_date):
        i, date = i_date
        names = titles([r[0] for r in cache[date][1]], date) if date in cache else None if args.offline else tracks_for(shows[date]['id'], date)
        done[0] += 1
        if done[0] % 200 == 0:
            print(f'  {done[0]}/{len(dates)}', flush=True)
        if not names:                       # no answer or no MP3s listed today: keep what we had
            names = old.get(date, []); failed.append(date)
        for n in names: idx[n].append(i)

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(work, enumerate(dates)))

    # Keep songs that appear more than once; one-offs are nearly all junk titles.
    # Titles that differ only in capitals or punctuation are one song: keep the commonest spelling.
    by = defaultdict(list)
    for n in idx: by[_norm(n)].append(n)
    for ns in by.values():
        best = max(sorted(ns), key=lambda n: len(idx[n]))
        for n in ns:
            if n != best: idx[best] += idx.pop(n)
    songs = {n: ','.join(b36(i) for i in sorted(set(v)))
             for n, v in sorted(idx.items()) if len(set(v)) > 1}
    json.dump({'d': dates, 's': songs}, open(OUT_FILE, 'w'), ensure_ascii=False, separators=(',', ':'))
    import os
    print(f'\n{len(songs)} songs across {len(dates)} shows -> {OUT_FILE} '
          f'({os.path.getsize(OUT_FILE)/1024:.0f} KB)')
    print(f'no answer or no MP3s, kept the old songs: {len(failed)} {failed[:9]}')
    top = sorted(idx.items(), key=lambda kv: -len(set(kv[1])))[:12]
    print('most-played:', ', '.join(f'{n} ({len(set(v))})' for n, v in top))

if __name__ == '__main__':
    sys.exit(main())
