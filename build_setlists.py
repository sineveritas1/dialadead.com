#!/usr/bin/env python3
"""
build_setlists.py — write setlists/YYYY.json: what the band played each night, set by set, in order.

The source is gdshowsdb by Jeff Smith and contributors (https://github.com/jefmsmit/gdshowsdb, MIT license,
kept in setlists/LICENSE.txt). It also knows nights nobody taped, which shows.json can't.

    {"1977-05-08": [{"venue": "...", "city": "Ithaca, NY", "sets": [{"name": "Set 1", "songs": ["Loser", "Lazy Lightning >"]}]}]}

- One entry per show, so an early and a late show on one date are two. " >" means it ran into the next song.
- Song names go through SONG_CANON, so they match our song pages.
- The source doesn't name its sets. A last set of one or two songs is called the encore.
- Where our tape of a night plainly disagrees (under 70% of its songs are in the list), the list is left out:
  one of the two has the wrong date. Then the page keeps the songs from the tape, A-Z.

Needs PyYAML. 31 small files from GitHub, kept in .setlists_cache/ (gitignored); delete that folder for fresh ones.
Run build_pages.py afterwards.
"""
import json, os, shutil, urllib.request
import yaml
from build_songs import canon

RAW, CACHE = 'https://raw.githubusercontent.com/jefmsmit/gdshowsdb/master/', '.setlists_cache'
AGREE = .7

def get(path):
    f = os.path.join(CACHE, os.path.basename(path))
    if not os.path.exists(f):
        os.makedirs(CACHE, exist_ok=True)
        with urllib.request.urlopen(RAW + path, timeout=30) as r: data = r.read()
        with open(f, 'wb') as o: o.write(data)
    return open(f, encoding='utf-8').read()

# Letters and spellings broken in the source.
FIX = {'Caf\ufffd': 'Café', 'Daniel\ufffdMeyer': 'Daniel-Meyer', 'K\ufffdbel': 'Köbel', 'R\ufffdsselsheim': 'Rüsselsheim', 'Z\ufffdnith': 'Zénith', 'Oakand': 'Oakland', 'Niagra': 'Niagara', 'Glen Falls': 'Glens Falls'}
def fixed(s):
    for a, b in FIX.items(): s = s.replace(a, b)
    return s

def show(v):
    sets = []
    for t in v[':sets'] or []:
        songs = [('Unidentified song' if s[':name'].startswith('unidentified') else canon(s[':name'])) + (' >' if s.get(':segued') else '') for s in t[':songs'] or []]
        if songs: sets.append({'name': f'Set {len(sets) + 1}', 'songs': songs})
    if len(sets) == 1: sets[0]['name'] = 'Setlist'
    elif sets and len(sets[-1]['songs']) <= (1 if len(sets) == 2 else 2): sets[-1]['name'] = 'Encore'
    if len(sets) == 2 and sets[1]['name'] == 'Encore': sets[0]['name'] = 'Setlist'
    if sets: sets[-1]['songs'][-1] = sets[-1]['songs'][-1].removesuffix(' >')
    place = [v[':city'], v[':state'] or v[':country']]
    return {'venue': fixed((v[':venue'] or '').strip()), 'city': fixed(', '.join(x for x in place if x)), 'sets': sets}

def main():
    from build_pages import songs_by_date
    tape, out, left = songs_by_date(), {}, []
    for y in range(1965, 1996):
        data = yaml.load(get(f'data/gdshowsdb/{y}.yaml'), getattr(yaml, 'CSafeLoader', yaml.SafeLoader))
        for k, v in sorted(data.items()): out.setdefault(k[:10].replace('/', '-'), []).append(show(v))
    for d, real in {'1970-03-24': '1970-03-23', '1982-11-26': '1982-11-25'}.items():     # one concert, dated a day apart by the tapes and the list
        if not any(x['sets'] for x in out.get(d, [])): out[d] = json.loads(json.dumps(out[real]))
    for d, shows in out.items():
        on_tape = set(tape.get(d, [])) - {'Drums', 'Space'}
        listed = {s.removesuffix(' >') for x in shows for t in x['sets'] for s in t['songs']}
        if listed and len(on_tape) > 3 and len(on_tape & listed) / len(on_tape) < AGREE and len(on_tape & listed) / len(listed - {'Drums', 'Space'} or listed) < AGREE:     # a tape with more on it (Dylan's sets, 1987) doesn't make the list wrong
            left.append(d)
            for x in shows: x['sets'] = []; x['disputed'] = True
    shutil.rmtree('setlists', ignore_errors=True); os.makedirs('setlists')
    for y in range(1965, 1996):
        with open(f'setlists/{y}.json', 'w', encoding='utf-8') as f:
            json.dump({d: x for d, x in out.items() if d.startswith(str(y))}, f, ensure_ascii=False, separators=(',', ':'))
    with open('setlists/LICENSE.txt', 'w', encoding='utf-8') as f:
        f.write('The setlists in this folder come from gdshowsdb by Jeff Smith and contributors:\nhttps://github.com/jefmsmit/gdshowsdb\n\n'
                'Changed by Dial-A-Dead: song titles made uniform, sets named, and nights that disagree with the tape left without a list.\n\n' + get('LICENSE.txt'))
    print(f'{len(out)} nights, {sum(any(x["sets"] for x in s) for s in out.values())} with a setlist; {len(left)} left out because the tape disagrees: {" ".join(left)}')

if __name__ == '__main__':
    main()
