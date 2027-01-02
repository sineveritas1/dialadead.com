#!/usr/bin/env python3
"""Regenerates tapes.json: what the player needs to know about the tapes whose tracks are out of order or misnamed. No network.

  python3 build_lengths.py --fetch    # the file list of every tape, into .tracks_cache.json
  python3 build_tapes.py              # check every tape, write tapes.json, and redo the track names in .tracks_cache.json

Most trouble is fixed for every tape by tapeTracks() (functions/_names.js and index.html, ported below): the title on the file an MP3 was made from beats a wrong one on the MP3,
and file names with one shape sort as numbers. FIX holds the rest, each checked by hand against the setlist and the tape's own notes (the audit of January 2027):
  by    'no': play in the order of the track numbers · 'name': plain file-name order
  last  files that play at the end: encores the taper put at the end of disc 1 so the show would fit its discs
  drop  files that are a second copy of another track
  name  titles for files with none, with a wrong one, or holding a song the label leaves out ("Scarlet Begonias > Fire on the Mountain")
Keys are recordings, not nights, so a fix never touches another tape of the night. Not part of the served site.
"""
import json, os, re
import build_songs as B

FIX = {
    'gd1966-11-18.169871.sbd.flegel.ciaffa.miller.flac2444': {'name': {'01 The Same Thing.mp3': 'The Same Thing', '02 New Minglewood Blues.mp3': 'New Minglewood Blues', "03 Nobody's Fault But Mine.mp3": "Nobody's Fault But Mine", '04 Beat It On Down The Line.mp3': 'Beat It On Down The Line', '05 Next Time You See Me.mp3': 'Next Time You See Me', "06 It's All Over Now, Baby Blue.mp3": "It's All Over Now, Baby Blue", '07 Viola Lee Blues.mp3': 'Viola Lee Blues'}},
    'gd68-08-23.sbd.sacks.52.sbefail.shnf': {'by': 'no'},
    'gd69-05-31.sbd.oleynick.76.sbeok.shnf': {'last': ['gd69-05-31d1t12.mp3', 'gd69-05-31d1t13.mp3']},
    'gd70-08-18.aud.yerys.1346.sbeok.shnf': {'name': {'gd70-08-18d2t01.mp3': 'Cryptical Envelopment > Drums'}},
    'gd70-09-17.aud.warner.16090.sbeok.shnf': {'name': {'gd70-09-17d1t13.mp3': "I Don't Know You"}},
    'gd1970-10-17.aud.linton.miller.119329.flac16': {'last': ['gd70-10-17d1t12.mp3']},
    'gd70-12-31.sbd-fm.7283.sbeok.shnf': {'name': {'gd70-12-31d1t07.mp3': 'Cryptical Envelopment > Drums > The Other One'}},
    'gd71-03-03.sbd.lai.6248.sbefail.shnf': {'name': {'gd71-03-03d2t207.mp3': 'Greatest Story Ever Told > Johnny B. Goode'}},
    'gd71-04-17.sbd.nayfield.121.122.sbeok.shnf': {'by': 'no'},
    'gd72-04-07.aud.hanno.6161.sbeok.shnf': {'name': {'gd72-04-07d1t03.mp3': 'Chinatown Shuffle > Me and My Uncle'}},
    'gd72-05-10.sbd.kaplan.1582.sbeok.shnf': {'name': {'gd72-05-10d1t04.mp3': 'China Cat Sunflower > I Know You Rider'}},
    'gd1972-10-26.sbd.miller.32717.sbeok.flac16': {'name': {'gd72-10-26d3t01.mp3': "Truckin' > Nobody's Fault But Mine Jam"}},
    'gd73-05-13.sbd.powell-ladner.24997.sbeok.shnf': {'last': ['gd73-05-13d1t15.mp3']},
    'gd1973-06-22.sbd.miller.88526.sbeok.flac16': {'name': {'gd73-06-22d4t02.mp3': "Truckin' > Nobody's Fault But Mine Jam > Jam"}},
    'gd1973-11-21.sbd.miller.88612.sbeok.flac16': {'name': {'gd73-11-21d3t05.mp3': "Uncle John's Band"}},
    'gd74-06-22.sbd.obv.30972.flacf': {'name': {'gd74-06-22sbdt38.mp3': 'Crowd/Tune Up'}},
    'gd1974-06-26.140081.sbd.miller.patched.flac1644': {'name': {'23Truckin.mp3': "Truckin' > The Other One > Spanish Jam"}},
    'gd1974-06-28.139780.sbd.miller.fixed.flac1644': {'name': {'20WeatherReportSuite.mp3': 'Weather Report Suite > Jam'}},
    'gd1974-08-05.131660.mtx.dusborne.flac16': {'name': {'gd74-08-05s2t10.mp3': "Truckin' > Jam > The Other One > Jam"}},
    'gd1969-06-11.145953.aud.flac1644': {'drop': ['s1t02 gd69-06-11.mp3', 's1t03 gd69-06-11.mp3', 's1t04 gd69-06-11.mp3', 's1t05 gd69-06-11.mp3', 's1t06 gd69-06-11.mp3', 's1t07 gd69-06-11.mp3', 's1t08 gd69-06-11.mp3', 's1t09 gd69-06-11.mp3', 's1t10 gd69-06-11.mp3']},      # Archive.org holds set 2's sound under set 1's names
    'gd1970-10-23.aud-wolfson.sketchy-bontempo.12227.shnf': {'drop': ['NRPS70-10-23-01.mp3', 'NRPS70-10-23-02.mp3', 'NRPS70-10-23-03.mp3', 'NRPS70-10-23-04.mp3']},      # the opening band, New Riders
    'gd71-04-29.sbd.frisco.16782.sbeok.shnf': {'drop': ['nrps71-04-29d1t01.mp3', 'nrps71-04-29d1t02.mp3', 'nrps71-04-29d1t03.mp3', 'nrps71-04-29d1t04.mp3', 'nrps71-04-29d1t05.mp3', 'nrps71-04-29d1t06.mp3', 'nrps71-04-29d1t07.mp3', 'nrps71-04-29d1t08.mp3', 'nrps71-04-29d1t09.mp3', 'nrps71-04-29d2t01.mp3', 'nrps71-04-29d2t02.mp3', 'nrps71-04-29d2t03.mp3', 'nrps71-04-29d2t04.mp3', 'nrps71-04-29d2t05.mp3', 'nrps71-04-29d2t06.mp3']},      # the same
    'gd76-07-16.menke.cribbs.16943.sbeok.shnf': {'drop': ['gd76-07-16menked2t0101.mp3', 'gd76-07-16menked2t0102.mp3']},
    'gd76-08-02.gatto.aj.245.sbeok.shnf': {'last': ['gd76-08-02d2t06.mp3', 'gd76-08-02d2t07.mp3'], 'name': {'gd76-08-02d2t02.mp3': "Lazy Lightnin' > Supplication"}},
    'gd1977-03-01.150848.sbd.flac16': {'name': {'3-18-77.mp3': 'Medley from 3/18/77'}},
    'gd78-11-13.aud.wiley.11483.sbeok.shnf': {'last': ['gd78-11-13d1t11.mp3']},
    'gd78-12-31.sbd.ashley.1667.sbeok.shnf': {'name': {'gd78-12-31d1t09.mp3': 'Stagger Lee > From the Heart of Me'}},
    'gd79-05-08.glassberg.vernon.18876.sbeok.shnf': {'last': ['gd79-05-08d1t01.mp3']},
    'gd1979-12-07.sbd.miller.23682.sbeok.shnf': {'last': ['gd79-12-07d1t14.mp3']},
    'gd1980-06-19.sbd.miller.80631.sbeok.flac16': {'last': ['gd80-06-19d1t11.mp3']},
    'gd1980-10-13.137297.sbd.bershaw-composite.flac16': {'name': {'Gd80-10-13s3t02Jam-samsonDelilah.mp3': 'Jam > Samson and Delilah'}},
    'gd80-12-28.sbd.cousinit.17421.sbeok.shnf': {'last': ['gd80-12-28d1t10.mp3']},
    'gd81-05-04.sbd.clugston.2250.sbeok.shnf': {'name': {'gd81-05-04d2t05.mp3': 'Playing in the Band > Drums'}},
    'gd81-07-10.nak300.munder.7314.sbeok.shnf': {'name': {'gd81-07-10d1t07.mp3': 'Cassidy > Brown-Eyed Women'}},
    'gd1981-08-16.sbd.unknown.32019.flac16': {'last': ['gd1981-08-16d1t11.mp3']},
    'gd81-12-30.sbd.munder.8211.sbeok.shnf': {'last': ['gd81-12-30d1t12.mp3']},
    'gd82-04-08.fob-senn421.miller.14543.sbeok.shnf': {'last': ['gd82-04-08d1t09.mp3']},
    'gd82-04-14.sbd.braverman.7629.sbeok.shnf': {'last': ['gd82-04-14d1t11.mp3']},
    'gd82-05-21.sbd.gorinsky.5041.sbeok.shnf': {'last': ['gd1982-05-21d1t11.mp3']},
    'gd82-07-17.sennheiser.willy.8483.sbeok.shnf': {'last': ['gd82-07-17d1t10.mp3']},
    'gd82-07-31.sbd.martinson.3419.sbeok.shnf': {'name': {'gd82-07-31d2t02.mp3': 'Scarlet Begonias > Fire on the Mountain'}},
    'gd1983-04-19.fob.nak700.rolfe.vernon-minor.83761.sbeok.flac16': {'name': {'gd83-04-19d1t03.mp3': "Friend of the Devil > It's All Over Now"}},
    'gd83-06-28.sennheiser.hogan.3593.sbeok.shnf': {'last': ['gd83-06-28d1t10.mp3', 'gd83-06-28d1t11.mp3']},
    'gd83-12-28.sbd.dodd.10312.sbeok.shnf': {'last': ['gd83-12-28d1t10encore.mp3']},
    'gd84-05-08.sbd.lai.2573.sbefail.shnf': {'by': 'name'},
    'gd84-10-05.sbd.sacks.2591.sbeok.shnf': {'name': {'gd84-10-05d1t09.mp3': 'Might as Well'}},
    'gd1984-12-28.142611.sbd.miller.flac1648': {'name': {'05DownInTheBottom_IAintSuperstitious.mp3': "Down in the Bottom > I Ain't Superstitious"}},
    'gd1985-03-24.beyerm88.tsuraci.78645.flac16': {'last': ['gd1985-03-24d1t09.mp3']},
    'gd85-04-06.sbd.miller.13467.sbeok.shnf': {'last': ['gd85-04-06d1t10.mp3']},
    'gd85-04-28.sbd.new.miller.28357.sbeok.flacf': {'last': ['gd85-04-28d1t08.mp3', 'gd85-04-28d1t09.mp3']},
    'gd85-07-02.sbd.bubba420.18249.sbeok.shnf': {'last': ['gd1985-07-02d1t08.mp3', 'gd1985-07-02d1t09.mp3']},
    'gd85-09-05.sbd.weiner.12180.sbeok.shnf': {'last': ['gd85-09-05d1t11.mp3']},
    'gd85-11-02.sbd.jim.14604.sbeok.shnf': {'last': ['gd85-11-02d1t10.mp3']},
    'gd85-11-10.sbd.barbella.12264.sbeok.shnf': {'last': ['gd85-11-10d1t09.mp3']},
    'gd85-11-16.sbd.18374.sbeok.shnf': {'last': ['gd1985-11-16d1t09.mp3']},
    'gd85-12-30.sbd.georges.1223.sbeok.shnf': {'last': ['gd85-12-30d1t12.mp3']},
    'gd1986-05-11.sbd.walker-scotton.miller.81626.flac16': {'last': ['gd86-05-11d1t11.mp3', 'gd86-05-11d1t12.mp3']},
    'gd86-12-28.sbd-matrix.miller.11495.sbeok.shnf': {'last': ['gd86-12-28d1t09.mp3']},
    'gd87-05-10.sbd.schneiderman.2256.sbeok.shnf': {'name': {'gd87-05-10d1t01.mp3': 'Mississippi Half-Step'}},
    'gd1987-08-12.sbd.walker-scotton.miller.81677.sbeok.flac16': {'name': {'gd87-08-12d2t11.mp3': 'The Mighty Quinn (Quinn the Eskimo)'}},
    'gd1987-11-08.sbd.walker-scotton.miller.85587.sbeok.flac16': {'last': ['gd87-11-08d1t10.mp3', 'gd87-11-08d1t11.mp3']},
    'gd88-03-16.sbd.willy.8864.sbeok.shnf': {'last': ['gd88-03-16d1t13.mp3', 'gd88-03-16d1t14.mp3']},
    'gd1988-04-04.sbd.miller.91162.sbeok.flac16': {'last': ['gd88-04-04d1t11.mp3']},
    'gd88-07-30.nak700-reutelhuber.miller.21092.sbeok.shnf': {'name': {'gd88-07-30d1t08.mp3': "The Music Never Stopped > Don't Ease Me In"}},
    'gd88-08-28.sbd.ladner.31107.sbeok.flacf': {'name': {'gd1988-08-28d2t05.mp3': 'The Other One'}},
    'gd88-09-22.sbd.miller.5290.sbeok.shnf': {'last': ['gd88-09-22d1t09.mp3']},
    'gd1989-03-28.sbd.walker-scotton.miller.81529.sbeok.flac16': {'name': {'gd89-03-28d3t06.mp3': 'Box of Rain'}},
    'gd1989-04-05.sbd.walker-scotton.miller.83501.sbeok.flac16': {'name': {'gd89-04-05d3t05.mp3': 'The Mighty Quinn (Quinn the Eskimo)'}},
    'gd89-04-08.sbd.26348.sbeok.shnf': {'last': ['gd89-04-08d1t10.mp3']},
    'gd89-04-13.sbd.nawrocki.5607.sbeok.shnf': {'last': ['gd1989-04-13d1t08.mp3']},
    'gd89-12-09.sbd.ladner.29754.sbeok.shnf': {'last': ['gd89-12-09d1t08.mp3']},
    'gd1989-12-28.sbd.miller.32254.sbeok.flac16': {'last': ['gd89-12-28d1t09.mp3']},
    'gd90-03-22.sbd.bertha-ashley.21433.sbeok.shnf': {'name': {'gd90-03-22Berthad2t06.mp3': 'Hey Jude > Dear Mr. Fantasy > Hey Jude Reprise'}},
    'gd1990-05-05.dsbd.nickspicks.4850.shnf': {'last': ['gd90-05-05d1t12.mp3'], 'name': {'gd90-05-05d1t12.mp3': 'Touch of Grey'}},
    'gd90-06-08.sbd-matrix.ladner.6935.sbeok.shnf': {'name': {'gd90-06-08d2t02.mp3': 'China Cat Sunflower > I Know You Rider'}},
    'gd90-06-10.sbd-matrix.miller-ladner.6937.sbeok.shnf': {'name': {'gd90-06-10d2t04.mp3': 'Crazy Fingers > Playing in the Band Jam'}},
    'gd90-06-23.sbd.ladner.28690.sbeok.shnf': {'name': {'gd90-06-23d1t02.mp3': 'Feel Like a Stranger'}},
    'gd90-07-12.sbd.mcatee.2582.sbeok.shnf': {'name': {'gd900712d3t3.mp3': 'Dear Mr. Fantasy > Hey Jude'}},
    'gd90-07-14.sbd.georges.463.sbeok.shnf': {'name': {'gd90-7-14_d1t03.mp3': 'Far from Me > Candyman'}},
    'gd1990-10-24.sbd.unknown.84961.sbeok.flac16': {'last': ['gd1990-10-24d1t10.mp3']},
    'gd90-12-09.sbd.ladner.5155.sbeok.shnf': {'name': {'gd90-12-09d3t02.mp3': 'The Wheel > Playing in the Band Reprise'}},
    'gd1991-03-28.sbd.miller.87732.sbeok.flac16': {'last': ['gd91-03-28d1t07.mp3']},
    'gd91-08-17.sbd.josephs.497.sbeok.shnf': {'last': ['gd91-08-17d1t01.mp3']},
    'gd92-03-21.sbd.braverman.17696.sbeok.shnf': {'last': ['gd92-03-21d1t08.mp3']},
    'gd92-03-23.sbd.zei.541.sbeok.shnf': {'last': ['gd92-03-23d1t11.mp3']},
    'gd92-05-25.sbd.wiley.16469.sbeok.shnf': {'last': ['gd92-05-25d1t09.mp3']},
    'gd93-09-20.sbd.wiley.8766.sbeok.shnf': {'name': {'gd93-09-20d3t05.mp3': "Baba O'Riley > Tomorrow Never Knows"}},
    'gd94-10-15.sbd.miller.27249.sbeok.flacf': {'last': ['gd94-10-15d1t09.mp3']},
}

num = lambda s: int((re.match(r'\s*(\d+)', str(s or '')) or [0, 0])[1])
def key(n, numeric):
    """Close to JavaScript's localeCompare: punctuation, then digits, then letters, capitals ignored."""
    n = n.lower(); part = re.findall(r'\d+|\D', n) if numeric else list(n)
    return [(1, int(p), '') if numeric and p.isdigit() else (1, ord(p), '') if p.isdigit() else (2, 0, p) if p.isalpha() else (0, 0, p) for p in part]
def tracks(files, fix=None):
    """tapeTracks() in Python. files: [[name, track number, title, title of the original, seconds], ...] -> [[file, title, seconds], ...] in playing order."""
    fix = fix or {}; drop, names, last = fix.get('drop', []), fix.get('name', {}), fix.get('last', [])
    al = [f for f in files if f[0] not in drop]; pool = [f for f in al if not re.search(r'[._](64|128)kb?\.mp3$|_vbr\.mp3$', f[0], re.I)] or al
    numeric = fix.get('by') != 'name' and len({re.sub(r'\d+', '#', f[0]) for f in pool}) == 1
    pool = sorted(pool, key=lambda f: (num(f[1]) if fix.get('by') == 'no' else 0, key(f[0], numeric))); seen, one = {}, []
    for f in pool:
        t = re.search(r't(\d{1,3})\.mp3$', f[0], re.I) or re.search(r'[-_](\d{2,3})\.mp3$', f[0], re.I)
        if t:
            d = re.search(r'[ds](\d+)t\d', f[0], re.I); k = (d[1] + '_' if d else '') + t[1]
            if any(abs(s - f[4]) < 3 for s in seen.setdefault(k, [])): continue      # the same number and length: a second copy
            seen[k].append(f[4])
        one.append(f)
    one = [f for f in one if f[0] not in last] + sorted((f for f in one if f[0] in last), key=lambda f: last.index(f[0]))
    return [[f[0], names.get(f[0]) or (f[3] if f[3] and not B._norm(f[2]).startswith(B._norm(f[3])) else f[2]) or f[0], f[4]] for f in one]

def rows(identifier, files): return [[t, s] for _, t, s in tracks(files, FIX.get(identifier))]

if __name__ == '__main__':
    C = json.load(open('.tracks_cache.json')); by = {v[0]: v[2] for v in C.values() if len(v) > 2}
    for i, f in FIX.items():
        have = {x[0] for x in by.get(i, [])}
        for x in [*f.get('last', []), *f.get('drop', []), *f.get('name', {})]:
            if i in by and x not in have: print('NO SUCH FILE', i, x)
        if i not in by: print('not the recommended tape any more:', i)
    for v in C.values():
        if len(v) > 2: v[1] = rows(v[0], v[2])
    with open('.tracks_cache.json.tmp', 'w') as f: json.dump(C, f)
    os.replace('.tracks_cache.json.tmp', '.tracks_cache.json')
    with open('tapes.json', 'w', encoding='utf-8') as f: json.dump(dict(sorted(FIX.items())), f, ensure_ascii=False, separators=(',', ':'))
    print(f'{len(FIX)} tapes -> tapes.json, {os.path.getsize("tapes.json") // 1024} KB')
