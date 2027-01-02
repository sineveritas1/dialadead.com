"""
build_today.py — writes today/01.json … today/12.json for the daily feed (functions/_today.js).
Run by build_pages.py. No network. Doing the joining here keeps the Function small and quick.

    {"05-08": [{"d": "1977-05-08", "w": "Barton Hall…, Ithaca, NY", "sbd": 1,
                "songs": ["Morning Dew", …up to 5], "long": ["Morning Dew"]}, …]}

"songs" are well-known ones on the tape that night. "long" are songs whose version that night
is one of the ten longest on tape (longest.json).
"""
import json, os, shutil
from collections import defaultdict

KNOWN = ['Dark Star', 'Morning Dew', 'St. Stephen', 'The Other One', 'Scarlet Begonias', 'Fire on the Mountain', 'Eyes of the World',
         'Playing in the Band', 'Terrapin Station', 'Help on the Way', "That's It for the Other One", 'Estimated Prophet', 'China Cat Sunflower', 'Truckin\'',
         'Sugaree', 'Althea', 'Shakedown Street', 'Jack Straw', 'Wharf Rat', 'Bertha', 'Uncle John\'s Band', 'Casey Jones', 'Sugar Magnolia',
         'Ripple', 'Friend of the Devil', 'Touch of Grey', 'Turn On Your Love Light', 'Viola Lee Blues', 'Not Fade Away', 'U.S. Blues']

def main(shows, songs, longest, where):
    long = defaultdict(list)
    for song, top in longest.items():
        if len(top) == 10:                          # a song with a handful of versions has no "ten longest"
            for d, *_ in top: long[d].append(song)
    rank = {s: i for i, s in enumerate(KNOWN)}; by = defaultdict(lambda: defaultdict(list))
    for d in sorted(shows):
        if shows[d].get('other') or not where({'venue': shows[d].get('venue')}): continue    # not a concert, or    # no known room: often a mislabeled tape, so not something to announce
        has = sorted((s for s in songs.get(d, []) if s in rank), key=rank.get)[:5]
        big = sorted((s for s in long[d] if s in rank), key=rank.get)[:3]
        by[d[5:7]][d[5:]].append({'d': d, 'w': where(shows[d]).replace('Coliseum Stadium', 'Coliseum'), 'sbd': int(shows[d].get('type') != 'aud'), 'songs': has, 'long': big})
    shutil.rmtree('today', ignore_errors=True); os.makedirs('today')
    for m, days in by.items():
        with open(f'today/{m}.json', 'w', encoding='utf-8') as f: json.dump(days, f, ensure_ascii=False, separators=(',', ':'))
