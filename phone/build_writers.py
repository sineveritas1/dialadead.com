#!/usr/bin/env python3
"""Who wrote each song -> service/writers.json. Read from the credits in the site's album articles (history/*.json), by majority. No network.
Run again after build_history.py.   python3 phone/build_writers.py"""
import glob, json, os, re, sys
from collections import Counter, defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); sys.path.insert(0, ROOT); sys.dont_write_bytecode = True
import build_songs as B
FULL = {'garcia': 'Jerry Garcia', 'hunter': 'Robert Hunter', 'weir': 'Bob Weir', 'barlow': 'John Perry Barlow', 'lesh': 'Phil Lesh', 'hart': 'Mickey Hart', 'kreutzmann': 'Bill Kreutzmann', 'mydland': 'Brent Mydland', 'mckernan': 'Pigpen',
        'petersen': 'Robert Petersen', 'welnick': 'Vince Welnick', 'berry': 'Chuck Berry', 'dylan': 'Bob Dylan', 'dixon': 'Willie Dixon', 'haggard': 'Merle Haggard', 'robbins': 'Marty Robbins', 'dawson': 'John Dawson', 'lennon': 'John Lennon', 'mccartney': 'Paul McCartney',
        'holly': 'Buddy Holly', 'cash': 'Johnny Cash', 'kristofferson': 'Kris Kristofferson', 'k godchaux': 'Keith Godchaux', 'd godchaux': 'Donna Jean Godchaux', 'grateful dead': 'the whole band', 'traditional': 'traditional'}
songs = {B._norm(s): s for s in json.load(open('songs.json'))['s']}; votes = defaultdict(Counter)
for f in glob.glob('history/*.json'):
    d = json.load(open(f, encoding='utf-8')); text = d.get('text', '') if isinstance(d, dict) else ''
    for m in re.finditer(r'"([^"\n]{3,60})"[^("\n]{0,12}\(([^()\n]{3,90})\)', text):
        who = [w.strip().lower().replace('.', '') for w in re.split(r',|&|/|\band\b|;', re.sub(r'arr(?:anged|\.).*', '', m[2], flags=re.I)) if w.strip()]; who = [w if w in FULL else w.split()[-1] if w else w for w in who]
        k = B._norm(B.canon(m[1])) if hasattr(B, 'canon') else B._norm(m[1])
        if k in songs and who and all(w in FULL for w in who): votes[songs[k]][tuple(dict.fromkeys(who))] += 1
out = {}
for s, c in sorted(votes.items()):
    same = Counter()
    for w, n in c.items(): same[tuple(sorted(w))] += n
    w, n = same.most_common(1)[0]
    if n >= 2 and n / sum(same.values()) > .6: out[s] = [FULL[x] for x in next(k for k, _ in c.most_common() if tuple(sorted(k)) == w)]
json.dump(out, open('phone/service/writers.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0); print(len(out), 'songs')
