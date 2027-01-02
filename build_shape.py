#!/usr/bin/env python3
"""build_shape.py: "The Shape of ..." pages (/shape/morning-dew), how loud each version of a song is from start to end.

  python3 build_shape.py --fetch   # get what .shape_cache.json lacks from Archive.org, then write the data
  python3 build_shape.py           # write shape/*.json again from the cache, no requests

Archive.org draws a small waveform picture of every track. Each column of it is one slice of the song, and its height is how
loud that slice is, so two small requests per night are enough and no audio is downloaded. The pace is build_songs.py's
(4 workers, 0.25s apart). The pages themselves are written by build_pages.py from shape/*.json, which are committed.

Say "measured" only for what this file measures. Who was in the band and what came before is documented; what it feels
like is for the listener. Loudness is relative to that version's own peak, and tapes differ, so never rank versions by volume."""
import io, json, os, statistics, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import urllib.parse
from urllib.parse import quote
import build_songs as B

SONGS = ['Morning Dew', 'Eyes of the World']
CACHE, W = '.shape_cache.json', 800
B.UA = 'song-shape-index/1.0 (4 workers, rate-limited)'

def get(url):
    for t in range(B.RETRIES):
        B._wait()
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': B.UA}), timeout=B.TIMEOUT).read()
        except Exception as e:
            if getattr(e, 'code', 0) in (401, 403, 404): return None
            time.sleep((5 if getattr(e, 'code', 0) in (429, 503) else 2) * 2 ** t)
    raise OSError('no answer')

def secs(v):
    try: return round(sum(float(x) * 60 ** i for i, x in enumerate(reversed(str(v or '').split(':')))))
    except ValueError: return 0

def heights(png):
    from PIL import Image
    im = Image.open(io.BytesIO(png)).convert('RGBA').getchannel('A'); w, h = im.size; p = im.load()
    return [sum(p[x, y] < 128 for y in range(h)) for x in range(w)], h

def fetch(song, dates, shows):
    c = json.load(open(CACHE)) if os.path.exists(CACHE) else {}; mine = c.setdefault(song, {})
    lock, bad, n = threading.Lock(), [], [0]
    def work(d):
        i = shows[d]['id']
        if mine.get(d, {}).get('id') == i or len(bad) > 15: return
        try:
            files = json.loads(get('https://archive.org/metadata/' + i) or '{}').get('files') or []
            hit = []
            for f in files:
                if not f.get('name', '').lower().endswith('.mp3'): continue
                name = B.clean_name(f.get('title') or f['name'])
                if B._norm(song) in [B._norm(x) for x in name.split('>')]: hit.append((secs(f.get('length')), name, f['name']))
            row = {'id': i, 'n': len(hit)}
            if hit:
                s, name, f = max(hit); row.update(secs=s, name=name, file=f)
                base = f.rsplit('.', 1)[0]; png = next((x['name'] for x in files if x.get('format') == 'PNG' and x['name'].rsplit('.', 1)[0] in (base, base.removesuffix('_vbr'))), None)
                b = png and get(f'https://archive.org/download/{i}/' + quote(png))
                if b: row['h'], row['H'] = heights(b)
        except Exception as e: bad.append((d, str(e)[:60])); return
        with lock:
            mine[d] = row; n[0] += 1
            if n[0] % 40 == 0: json.dump(c, open(CACHE, 'w')); print(n[0], flush=True)
    with ThreadPoolExecutor(B.WORKERS) as ex: list(ex.map(work, dates))
    json.dump(c, open(CACHE, 'w')); print(f'{song}: fetched {n[0]}, failed {bad}')

def dates_of(song):
    S = json.load(open('songs.json')); return [S['d'][int(x, 36)] for x in S['s'][song].split(',')]

# ── Measured ──
N, BARS = 120, ' ▁▂▃▄▅▆▇█'
def squeeze(h, n):
    b = [statistics.fmean(h[i * len(h) // n:(i + 1) * len(h) // n]) for i in range(n)]; top = max(b) or 1
    return [round(x / top * 100) for x in b]
blocks = lambda v: ''.join(BARS[max(1, round(statistics.fmean(v[i * len(v) // 60:(i + 1) * len(v) // 60]) / 100 * 8))] for i in range(60))

def measure(r):
    """Levels are percent of this version's own loudest slice. The valley is the quietest stretch (a twentieth of the song) in the
    middle, away from the soft start and the crowd at the end."""
    v, s = squeeze(r['h'], N), r['secs']; k = N // 20
    roll = [statistics.fmean(v[i:i + k]) for i in range(N - k + 1)]; at = lambda i: round((i + k / 2) / N * s)
    lo = min(range(N * 35 // 100, N * 80 // 100), key=lambda i: roll[i]); hi = max(range(len(roll)), key=lambda i: roll[i])
    up = next((i for i in range(lo, len(roll)) if roll[i] >= .85 * max(roll[lo:])), lo)
    return {'seconds': s, 'levels': v, 'quietest_at': at(lo), 'quietest_level': round(roll[lo]), 'loudest_at': at(hi), 'climb_seconds': max(0, at(up) - at(lo))}

# ── Documented: the band that year, and the songs either side ──
PLAYS = {'jerry-garcia': ('Jerry Garcia', 'lead guitar, vocals'), 'bob-weir': ('Bob Weir', 'rhythm guitar, vocals'), 'phil-lesh': ('Phil Lesh', 'bass, vocals'),
         'bill-kreutzmann': ('Bill Kreutzmann', 'drums'), 'mickey-hart': ('Mickey Hart', 'drums, percussion'), 'ron-pigpen-mckernan': ('Ron “Pigpen” McKernan', 'organ, harmonica, vocals'),
         'tom-constanten': ('Tom Constanten', 'keyboards'), 'keith-godchaux': ('Keith Godchaux', 'piano, keyboards'), 'donna-jean-godchaux': ('Donna Jean Godchaux', 'vocals'),
         'brent-mydland': ('Brent Mydland', 'keyboards, vocals'), 'vince-welnick': ('Vince Welnick', 'keyboards, vocals')}
KIND = {'sbd': 'soundboard', 'mix': 'soundboard + audience', 'mtx': 'matrix', 'aud': 'audience'}

def beside(song, nights):
    for x in nights or []:
        for t in x['sets']:
            names = [n.removesuffix(' >') for n in t['songs']]
            if song in names:
                i = names.index(song); return {'set': t['name'], 'before': names[i - 1] if i else None, 'after': names[i + 1] if i + 1 < len(names) else None}
    return {}

def clock(s): return f'{s // 60}:{s % 60:02d}'
def words(m):
    """The measurements as a sentence, and nothing more than the measurements."""
    q = m['quietest_level']; how = 'almost nothing' if q < 15 else 'very quiet' if q < 30 else 'quiet' if q < 50 else ''
    first = statistics.fmean(m['levels'][:N // 8]); start = 'Starts softly' if first < 35 else 'Starts at a medium level' if first < 65 else 'Starts loud'
    mid = f"drops to {how} around {clock(m['quietest_at'])}" if how else 'never gets very quiet'
    return f"{start}, {mid}" + (f", then takes about {clock(m['climb_seconds'])} to build back up" if how and m["climb_seconds"] >= 20 else '') + f". Loudest around {clock(m['loudest_at'])}."

def by_year(nights):
    y = {}
    for d, (b, _) in nights.items(): y.setdefault(d[:4], []).append(b)
    return {k: {'median_bpm': round(statistics.median(v)), 'nights': len(v)} for k, v in y.items()}

PIECES = {('Eyes of the World', '1973-08-04'), ('Eyes of the World', '1975-08-13')}      # the tape splits the song, so this track is only part of it
def slug(song):
    from build_pages import slug as f; return f(song)

def write(song, shows):
    from build_connections import ERAS, TENURE
    import setlist_pages as SL
    SITE, path = 'https://dialadead.com', f'shape/{slug(song)}.json'; sets = SL.load(); got = {}
    if os.path.exists(CACHE): got = {d: {**measure(r), 'file': f"{r['id']}/{r['file']}"} for d, r in json.load(open(CACHE)).get(song, {}).items() if 'h' in r and '>' not in r['name'] and (song, d) not in PIECES}
    if not got: got = {v['date']: {**v['measured'], 'file': urllib.parse.unquote(v['stream_url'].split('/download/')[1])} for v in json.load(open(path))['versions']}      # no cache here: keep what was measured
    tempo = json.load(open('shape/tempo.json')).get(song) if os.path.exists('shape/tempo.json') else None; from shape_pages import SONGS as INFO; info = INFO[song]
    vs = []
    for d, m in sorted(got.items()):
        if d not in shows: continue
        w = shows[d]; m = {k: x for k, x in m.items() if k not in ('shape', 'words', 'length', 'bpm')}; file = m.pop('file')
        if tempo and d in tempo['nights']: m['bpm'] = tempo['nights'][d][0]
        vs.append({'date': d, 'venue': w['venue'], 'city': w['city'], 'recording': KIND.get(w['type'], w['type']), 'page_url': f'{SITE}/show/{d}',
                   'play_url': f'{SITE}/?mix={d}:{quote(song).replace("%20", "+")}', 'stream_url': 'https://archive.org/download/' + quote(file),
                   'measured': {'length': clock(m['seconds']), 'shape': blocks(m['levels']), 'words': words(m), **m},
                   'documented': {'in_the_band': [f'{n} ({p})' for k, (n, p) in PLAYS.items() if any(a <= d <= b for a, b in TENURE[k])], **beside(song, sets.get(d))}})
    eras = []
    for yrs, name, a, b, *_ in ERAS:
        x = [v['measured'] for v in vs if a <= v['date'] <= b]
        if len(x) < 3: continue
        mid = lambda k: round(statistics.median(m[k] for m in x)); avg = [round(statistics.fmean(c)) for c in zip(*(m['levels'] for m in x))]
        eras.append({'years': yrs, 'name': name, 'versions': len(x), 'median_length': clock(mid('seconds')), 'median_quietest_level': mid('quietest_level'), 'shape': blocks(avg), 'levels': avg})
    out = {'song': song, 'what': 'How loud each version is from start to end, measured from the waveform picture Archive.org makes of every track.',
           'how_to_read': {'shape': 'Sixty blocks, left to right, from the start of the track to the end. Taller is louder.', 'levels': f'{N} numbers. 100 is the loudest slice of that same version.',
                           'quietest_at': 'Seconds from the start, in the middle of the song. Add &t=SECONDS to a play_url to start there.', 'bpm': 'Beats per minute, where a tape of that night has a reading.', 'measured': 'Calculated from the recording.',
                           'documented': 'From setlists (gdshowsdb) and the band’s history. in_the_band is who was a member then, not proof of who played.'},
           'limits': ['Loudness only: it does not show notes, mood or who is soloing.', 'Each version is compared with its own peak, and tapes were made differently, so do not rank versions by volume.',
                      'Tracks can start early or end late, so the edges may be tuning or crowd noise.'],
           'page_url': f'{SITE}/shape/{slug(song)}', 'song_page': f'{SITE}/song/{slug(song)}', 'license': 'https://creativecommons.org/licenses/by/4.0/', **({'tempo': {'by_year': by_year(tempo['nights']), 'how': f"Readings Archive.org made with Essentia, with double counting fixed where it happens. Checked on {len(tempo['checked'])} fan-made tapes: " + (f"the chords come round every {tempo['beats_per_round']} beats on each." if 'beats_per_round' in tempo else 'the verse chords of one night, sped up or slowed down to line up with the others, give the same speeds.'), 'checked': tempo['checked']}} if tempo else {}),
           'elsewhere': info['elsewhere'], 'fan_favorites': info['fans'], 'eras': eras, 'versions': vs}
    os.makedirs('shape', exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print(f'{path}: {len(vs)} versions, {os.path.getsize(path) // 1024} KB')

if __name__ == '__main__':
    shows = json.load(open('shows.json'))
    if '--fetch' in sys.argv:
        for s in SONGS: fetch(s, dates_of(s), shows)
    for s in SONGS: write(s, shows)
