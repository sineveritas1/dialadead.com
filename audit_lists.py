#!/usr/bin/env python3
"""
audit_lists.py: do our own lists agree with each other? No network, about ten seconds. audit_shows.py is the one that asks Archive.org whether each tape still plays.
Needs .tracks_cache.json (build_lengths.py writes it) for the tape checks. Fix what it finds in show_fixes.py, then run the builders in the order CLAUDE.md gives. Not part of the served site.
"""
import json, math, os, re, sys
from collections import Counter
import build_songs as B, setlist_pages as L, show_fixes as F

S = json.load(open('shows.json', encoding='utf-8')); J = json.load(open('songs.json', encoding='utf-8')); raw = L.load(); bad = 0
T = json.load(open('.tracks_cache.json')) if os.path.exists('.tracks_cache.json') else {}
O = json.load(open('orbs.json', encoding='utf-8'))['shows']
def report(what, rows, note=False):
    global bad
    if not note: bad += len(rows)
    print(f'{"note" if note else "FIX " if rows else "ok  "} {len(rows):4}  {what}')
    for r in rows[:12]: print('           ', r)
    if len(rows) > 12: print(f'            and {len(rows) - 12} more')

SKIP = {L.UNKNOWN, 'Drums', 'Space'}
listed = {d: {L.bare(s) for x in v for t in x['sets'] for s in t['songs']} - SKIP for d, v in raw.items()}
freq = Counter(q for v in listed.values() for q in v); w = lambda a: sum(math.log(3000 / (1 + freq[q])) for q in a)
tape = {d: {L.bare(s) for s in B.titles([r[0] for r in T[d][1]], d)} - SKIP for d in S if T.get(d)}

report('no venue', [d for d in S if not S[d].get('venue', '').strip()])
report('venue or city that is not a place', [(d, S[d]['venue'], S[d]['city']) for d in S if re.search(r'unknown|various|multiple|compilation, compilation|\?', S[d]['venue'] + S[d]['city'], re.I)])
report('city spelled another way', [(d, S[d]['city']) for d in S if F.tidy(S[d]['city']) != S[d]['city']])
report('recording used for two nights', [i for i, n in Counter(s['id'] for s in S.values()).items() if n > 1])
def named(d):
    m = re.search(r'gd[._-]?((?:19)?\d\d)[-._](\d\d)[-._](\d\d)', S[d]['id']); return not m or f'19{m[1][-2:]}-{m[2]}-{m[3]}' == d
report('recording whose own name says another date', [(d, S[d]['id']) for d in S if not named(d)])
report('tape is another night (one digit off, same songs)', [(d, x) for d in S if not listed.get(d) and len(tape.get(d, ())) > 7 for x in listed
        if sum(a != b for a, b in zip(d, x)) in (1, 2) and abs(int(d[:4]) - int(x[:4])) + abs(int(d[5:7]) - int(x[5:7])) > 0 and w(tape[d] & listed[x]) > .8 * w((tape[d] & set(freq)) | listed[x])])
report('broken letters', [(d, x['venue'], x['city']) for d, v in raw.items() for x in v if '\ufffd' in json.dumps(x, ensure_ascii=False)] + [d for d in S if '\ufffd' in S[d]['venue'] + S[d]['city']])
report('no orb', [d for d in S if d not in O])
report('two orbs alike', [c for c, n in Counter(tuple(o['colors']) for o in O.values()).items() if n > 1])
report('no page', [d for d in S if not os.path.exists(f'show/{d}.html')])
report('page for a night that is on no list', [f for f in os.listdir('show') if f.endswith('.html') and f[:-5] not in S and f[:-5] not in raw])
report('song index points at a night we do not list', [d for d in J['d'] if d not in S])
report('track cache is for another recording (run build_lengths.py)', [d for d in S if T and T.get(d, [''])[0] != S[d]['id']])
report('tape holds under 60% of the setlist', [(d, f'{len(tape[d] & listed[d]) / len(listed[d]):.0%}', S[d]['id']) for d in S if len(listed.get(d, ())) > 7 and len(tape.get(d, ())) and len(tape[d] & listed[d]) < .6 * len(listed[d])], True)
report('no setlist in order', [d for d in S if not listed.get(d)], True)
on = {J['d'][int(o, 36)] for v in J['s'].values() for o in v.split(',')}
report('tape with no song names', [d for d in S if d not in on], True)
import build_tapes as P
TP = json.load(open('tapes.json', encoding='utf-8')); have = {v[0]: {x[0] for x in v[2]} for v in T.values() if len(v) > 2}
report('tapes.json is older than build_tapes.py', [i for i in P.FIX if TP.get(i) != json.loads(json.dumps(P.FIX[i]))])
report('track fix for a file the tape does not have', [(i, x) for i, f in TP.items() if i in have for x in [*f.get('last', []), *f.get('drop', []), *f.get('name', {})] if x not in have[i]])
report('encore plays before the show is over', [(d, e) for d in S if len(T.get(d, ())) > 1 and len(T[d][1]) > 7 and len(raw.get(d, [])) == 1 for v in raw[d] if v['sets'] and len(v['sets']) > 1 and v['sets'][-1]['name'].lower().startswith('encore')
        for e in [L.bare(v['sets'][-1]['songs'][-1])] for o in [[x for t, _ in T[d][1] for x in B.titles([t], d)]] if o.count(e) == 1 and sum(e in map(L.bare, x['songs']) for x in v['sets']) == 1 and o.index(e) < len(o) * .6])
# Every MCP tool has to be named wherever we list them (the rule is "When a tool is added or changed" in CLAUDE.md).
R = lambda f: open(f, encoding='utf-8').read(); M = R('functions/mcp.js'); tools = re.findall(r"^  tool\('(\w+)'", M, re.M)
report('MCP tool missing from a page that lists them', [(t, f) for t in tools for f in ('agents.html', 'llms.txt', 'agents.md', 'index.md') if not re.search(rf'\b{t}\b', R(f))])
report('wrong number of tools in the text', [(f, m[0]) for f in ('agents.html', 'llms.txt', 'README.md', 'build_resources.py', 'build_plugin.py', 'openapi.json') for m in re.finditer(r'\b(\d+) tools\b', R(f)) if int(m[1]) != len(tools)])
_t = {x['table'] for x in json.load(open('datasets/index.json', encoding='utf-8'))['tables']}; _e = set(re.findall(r"'(\w+)'", re.search(r"table:\{type:'string',enum:\[(.*?)\]", M)[1]))
report('data table missing from dead_data, or the other way round', sorted(_t ^ _e))
report('data file missing from llms.txt or openapi.json', [(t, f) for t in _t for f in ('llms.txt', 'openapi.json') if f'/datasets/{t}.csv' not in R(f)])
report('server.json and functions/mcp.js say different versions', [v for v in [json.loads(R('server.json'))['version']] if f"'{v}'" not in M and f'"{v}"' not in M])
print(f'\n{len(S)} shows, {len(J["s"])} songs, {sum(map(bool, listed.values()))} setlists, {len(O)} orbs. {bad} to fix.'); sys.exit(bool(bad))
