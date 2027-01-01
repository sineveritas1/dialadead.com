#!/usr/bin/env python3
"""build_tempo.py: how fast a song was played, night by night. Run it before build_shape.py, which puts it on the page.

  python3 build_tempo.py --fetch   # get what .tempo_cache.json lacks from Archive.org, then write the data
  python3 build_tempo.py           # write shape/tempo.json again from the cache, no requests

Archive.org has run a program called Essentia on some tapes. It leaves a file of readings for each track, tempo and key
included. We use any tape of the night that has one. Three small requests per night at most, at build_songs.py's pace.

The readings can't be published raw: Essentia often counts double (Morning Dew "150"). So each song needs a check that can't double
count: how many seconds its chords take to come round again. Take about ten fan-made tapes across the years (never soundboards: those are
stream only), find that time from the chroma, and see how many beats fit in one round. For Morning Dew it is 16 on all eleven tapes.
Eyes of the World was read right the first time. Its readings bunch at 105 and 140 in the '80s, which looks like a 3-to-4 miscount but is not:
the verse chords of March 25, 1990, sped up or slowed down until they line up with 15 other fan tapes, give the same speeds."""
import gzip, json, os, sys, threading, urllib.parse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import build_songs as B
from build_shape import dates_of, get, secs

SONGS, CACHE = ['Morning Dew', 'Eyes of the World'], '.tempo_cache.json'

def tapes():
    """date -> tapes with readings"""
    by, cur = defaultdict(list), ''
    while True:
        q = {'q': 'collection:GratefulDead AND format:"Essentia Low GZ"', 'fields': 'identifier,date', 'count': 10000, **({'cursor': cur} if cur else {})}
        r = json.loads(get('https://archive.org/services/search/v1/scrape?' + urllib.parse.urlencode(q)))
        for x in r['items']: by[str(x.get('date', ''))[:10]].append(x['identifier'])
        cur = r.get('cursor')
        if not cur: return by

def fetch(song, dates, shows):
    c = json.load(open(CACHE)) if os.path.exists(CACHE) else {}; mine = c.setdefault(song, {}); by = tapes(); lock, bad = threading.Lock(), []
    def work(d):
        if d in mine or len(bad) > 15: return
        row = {'tapes': len(by[d])}
        try:
            for i in sorted(by[d], key=lambda i: i != shows[d]['id'])[:3]:          # our own pick first
                files = json.loads(get('https://archive.org/metadata/' + i) or '{}').get('files') or []; names = {f['name'] for f in files}
                hit = [(secs(f.get('length')), f['name'].rsplit('.', 1)[0]) for f in files if f['name'].lower().endswith(('.flac', '.shn', '.mp3')) and B._norm(B.clean_name(f.get('title') or f['name'])) == B._norm(song)]
                hit = [(s, b) for s, b in hit if b + '_esslow.json.gz' in names]
                if not hit: continue
                s, b = max(hit); z = get(f'https://archive.org/download/{i}/' + urllib.parse.quote(b + '_esslow.json.gz'))
                if not z: continue
                j = json.loads(gzip.decompress(z)); r, t = j['rhythm'], j['tonal']
                row.update(id=i, file=b, secs=s, bpm=r['bpm'], peak1=r['bpm_histogram_first_peak_bpm'], peak2=r['bpm_histogram_second_peak_bpm'], onset=r['onset_rate'], beats=r['beats_position'], key=[t['key_key'], t['key_scale'], t['key_strength']]); break
        except Exception as e: bad.append((d, str(e)[:60])); return
        with lock:
            mine[d] = row
            if len(mine) % 40 == 0: json.dump(c, open(CACHE, 'w')); print(len(mine), flush=True)
    with ThreadPoolExecutor(B.WORKERS) as ex: list(ex.map(work, [d for d in dates if by[d]]))
    json.dump(c, open(CACHE, 'w')); print(f'{song}: {len(mine)} nights asked, {sum("bpm" in r for r in mine.values())} read, failed {bad}')

# beats: in one round of the chords. rounds: date -> [seconds per round, tape]. halve: readings above this are counted double.
# skip: readings that could be either, so they are left out.
CHECKS = {'Morning Dew': {'beats': 16, 'halve': 103, 'skip': (85, 103), 'rounds': {
    '1967-09-15': [10.2, 'gd67-09-15.aud.vernon.9192.sbeok.shnf'], '1968-11-22': [11.9, 'gd1968-11-22.aud-goodbear.cotsman.21933.sbefail.shnf'],
    '1969-09-27': [13.2, 'gd1969-09-27.early.aud.warner-jupillej.12064.sbeok.shnf'], '1970-11-08': [12.4, 'gd70-11-08.aud.owens.23474.sbeok.shnf'],
    '1972-11-13': [16.0, 'gd72-11-13.aud.hanno.10089.sbeok.shnf'], '1977-05-08': [14.8, 'gd1977-05-08.152379.aud.petrunis.flac2448'],
    '1980-09-02': [14.4, 'gd1980-09-02.aud.unknown.26094.sbeok.shnf'], '1984-05-08': [14.0, 'gd1984-05-08.172138.5-1.tobin.flac1648'],
    '1987-07-07': [15.8, 'gd1987-07-07.124756.weber-small.hillwig.cmc44.flac16'], '1990-07-18': [13.7, 'gd1990-07-18.137862.km54.patched.flac16'],
    '1994-10-07': [11.5, 'gd1994-10-07.124412.C38B.roberts.flac16']}},
    # tapes: date -> [bpm, tape], from lining up the chords. keep: the range those tapes cover; readings outside it are left out.
    'Eyes of the World': {'keep': (97, 150), 'tapes': {'1973-06-10': [109, 'gd1973-06-10.178677.aud.pape.rice.andrewf.flac2448'], '1974-08-06': [110, 'gd1974-08-06.135848.aud.cooper.berger.flac24'], '1976-06-09': [124, 'gd1976-06-09.aud.maizner.berger.99064.flac16'], '1978-04-08': [117, 'gd1978-04-08.147788.shure.sm57.sublette.miller.clugston.flac2496'], '1985-02-18': [100, 'gd1985-02-18.nak100.holtz.lmpp.105539.flac16'], '1985-04-08': [142, 'gd1985-04-08.175955.senn.me80.hessberg.miller.clugston.flac2496'], '1986-03-20': [109, 'gd1986-03-20.164742.nak304.thomas.miller.clugston.flac2496'], '1986-04-12': [144, 'gd1986-04-12.151150.aud.lohr.vernon.flac2496'], '1987-07-07': [114, 'gd1987-07-07.aud.bandrofcheck.82271.sbeok.flac16'], '1987-08-15': [104, 'gd1987-08-15.nakcm304.beckham.suraci.82167.sbeok.flac16'], '1988-04-01': [117, 'gd1988-04-01.nak300.pasternak.andrewf.90921.sbeok.flac16'], '1988-10-02': [102, 'gd1988-10-02.168661.superscopeEC7.ont.flac1644'], '1989-04-30': [126, 'gd1989-04-30.fob.alabamabob.andrewf.95853.flac16'], '1990-03-19': [127, 'gd1990-03-19.149333.FOB.Schoeps.Mattes.Miller.Noel.reMaster.t-flac1648'], '1990-03-25': [100, 'gd90-03-25.fob-schoeps-mattes.miller.28389.sbeok.shnf'], '1991-09-17': [110, 'gd1991-09-17.senn-ME80.wklitz.94213.flac16']}}}

def write():
    if not os.path.exists(CACHE): return print('no cache here: shape/tempo.json stays as it is')
    c, out = json.load(open(CACHE)), {}
    for song in SONGS:
        k = CHECKS[song]; n = {}
        for d, r in sorted(c.get(song, {}).items()):
            if 'bpm' not in r: continue
            if 'tapes' in k:
                if k['keep'][0] <= round(r['bpm']) <= k['keep'][1]: n[d] = [round(r['bpm']), r['id']]
                continue
            if k['skip'][0] <= r['bpm'] <= k['skip'][1]: continue
            n[d] = [round(r['bpm'] / 2 if r['bpm'] > k['halve'] else r['bpm']), r['id']]
        if 'tapes' in k:
            for d, (x, tape) in k['tapes'].items(): n.setdefault(d, [x, tape])
            out[song] = {'checked': {d: {'bpm': x, 'tape': t} for d, (x, t) in k['tapes'].items()}, 'nights': dict(sorted(n.items()))}; print(f'{song}: tempo on {len(n)} nights'); continue
        for d, (s, tape) in k['rounds'].items(): n.setdefault(d, [round(60 * k['beats'] / s), tape])
        out[song] = {'beats_per_round': k['beats'], 'checked': {d: {'seconds_per_round': s, 'bpm': round(60 * k['beats'] / s), 'tape': t} for d, (s, t) in k['rounds'].items()}, 'nights': dict(sorted(n.items()))}
        print(f'{song}: tempo on {len(n)} nights')
    with open('shape/tempo.json', 'w') as f: json.dump(out, f, separators=(',', ':'))

if __name__ == '__main__':
    shows = json.load(open('shows.json'))
    if '--fetch' in sys.argv:
        for s in SONGS: fetch(s, dates_of(s), shows)
    write()
