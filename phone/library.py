#!/usr/bin/env python3
"""The music kept at home: audience tapes only, because those are the ones Archive.org offers as downloads.

  python3 library.py pick            choose the best downloadable tape of each night -> local.json (about a minute)
  python3 library.py get --count 25  download the 25 most-loved nights that are not here yet
  python3 library.py get 1977-05-08  download one night
  python3 library.py get --all       everything, over several nights. Stop and restart any time
  python3 library.py warm            save every tape's file list, so the local MCP can answer with no internet

Soundboards are stream-only at the band's request. They are never downloaded: each tape's own record is checked
just before, and anything restricted or unclear is skipped. One file at a time, with pauses.
"""
import argparse, json, os, re, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get('DAD_REPO') or os.path.dirname(HERE)
DATA = os.environ.get('DAD_DATA', '/var/lib/dialadead')
sys.dont_write_bytecode = True
os.chdir(REPO); sys.path.insert(0, REPO)
import build_shows as S, build_tapes as T

LIB, META, LOCAL = (os.path.join(DATA, p) for p in ('library', 'meta', 'local.json'))
S.CACHE_FILE = os.path.join(DATA, 'archive_list.json')
S.FIELDS += ',collection,access-restricted-item'
LOUD = 'loudnorm=I=-18:TP=-3:LRA=11,aresample=8000'          # the same as LOUD in service/server.mjs
many = lambda v: v if isinstance(v, list) else [v] if v else []
safe = lambda f: re.sub(r'[^A-Za-z0-9_-]', '_', re.sub(r'\.mp3$', '', f, flags=re.I))   # the same as safe() in service/server.mjs
site = lambda: json.load(open('shows.json', encoding='utf-8'))
secs = lambda v: sum(float(x) * 60 ** i for i, x in enumerate(reversed(str(v or 0).split(':'))))

def write(path, data):
    with open(path + '.part', 'w', encoding='utf-8') as fh: json.dump(data, fh, separators=(',', ':'))
    os.replace(path + '.part', path)

def allowed(m):
    """May this tape be downloaded? m is a record from the list or from the tape's own metadata."""
    return 'stream_only' not in many(m.get('collection')) and str(m.get('access-restricted-item', '')).lower() != 'true' and S.lineage(m) == 'aud'

def pick(refresh=False):
    shows, by = site(), {}
    for it in S.load_items(refresh):
        d = S.parse_date(it.get('date'))
        if d in shows and not S.is_non_concert(it) and not S.has_bogus_date(it): by.setdefault(d, []).append(it)
    out = {}
    for d, show in shows.items():
        recs = by.get(d, []); ok = [r for r in recs if allowed(r)]
        if not ok: continue
        # The site's own tape when it is one of these, so nobody hears a worse one than they have to.
        best = next((r for r in ok if r['identifier'] == show['id']), None) or max(ok, key=S.score)
        out[d] = {'id': best['identifier'], 'loved': max(int(r.get('downloads') or 0) for r in recs)}
    write(LOCAL, dict(sorted(out.items())))
    same = sum(shows[d]['id'] == v['id'] for d, v in out.items())
    print(f'{len(out)} of {len(shows)} nights have a tape we may keep. For {same} it is the site\'s own pick.')

def metadata(i, fresh=False):
    """The same saved copy the show service reads (meta/ID.json)."""
    f = os.path.join(META, i + '.json')
    if not fresh and os.path.exists(f): return json.load(open(f, encoding='utf-8'))['meta'], False
    for n in range(4):
        try:
            with urllib.request.urlopen(f'https://archive.org/metadata/{i}', timeout=30) as r: m = json.load(r)
            break
        except Exception as e:
            if n == 3: raise
            print(f'   {type(e).__name__}, waiting'); time.sleep(15 * 2 ** n)
    if not m.get('files'): raise ValueError('no files listed')
    write(f, {'saved': int(time.time() * 1000), 'meta': m}); return m, True

def files(i, m):
    by = {f['name']: f for f in m['files']}
    rows = [[f['name'], f.get('track'), f.get('title') or '', (by.get(f.get('original')) or {}).get('title') or '', secs(f.get('length'))] for f in m['files'] if f['name'].lower().endswith('.mp3')]
    return [n for n, _, _ in T.tracks(rows, T.FIX.get(i))]

def get(i, originals):
    import internetarchive as ia
    d = os.path.join(LIB, i); done = os.path.join(d, 'done.json')
    if os.path.exists(done): return 'here'
    m, _ = metadata(i, fresh=True); md = m['metadata']
    if m.get('is_dark') or not allowed(md) or md.get('identifier') != i: return 'skipped: not offered as a download'
    names = files(i, m); item = ia.get_item(i); os.makedirs(d, exist_ok=True); raw = os.path.join(DATA, 'originals' if originals else 'incoming', i)
    os.makedirs(raw, exist_ok=True)
    if len({safe(n) for n in names}) != len(names) or not names: return 'skipped: file names clash or no MP3s'
    for k, n in enumerate(names, 1):
        dst = os.path.join(d, safe(n) + '.ulaw')
        if os.path.exists(dst): continue
        print(f'   {k}/{len(names)} {n}', flush=True)
        item.download(files=[n], destdir=raw, no_directory=True, ignore_existing=True, checksum=True, retries=5, ignore_errors=False)
        src = os.path.join(raw, n); subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', src, '-vn', '-ac', '1', '-af', LOUD, '-ar', '8000', '-f', 'mulaw', dst + '.part'], check=True)
        os.replace(dst + '.part', dst)
        if not originals: os.unlink(src)
        time.sleep(2)
    if not originals:
        try: os.rmdir(raw)
        except OSError: pass
    write(done, {'tracks': len(names)}); return 'saved'

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('what', choices=['pick', 'get', 'warm']); a.add_argument('dates', nargs='*')
    a.add_argument('--count', type=int, default=0); a.add_argument('--all', action='store_true')
    a.add_argument('--refresh', action='store_true', help='pick: ask Archive.org again even if the list is under a day old')
    a.add_argument('--originals', action='store_true', help='get: keep the MP3s too (about 400 GB for everything)')
    o = a.parse_args(); [os.makedirs(p, exist_ok=True) for p in (LIB, META)]
    if o.what == 'pick': return pick(o.refresh)
    if not os.path.exists(LOCAL): pick()
    local = json.load(open(LOCAL))
    if o.what == 'warm':
        ids = list(dict.fromkeys([v['id'] for v in site().values()] + [v['id'] for v in local.values()]))
        for n, i in enumerate(ids, 1):
            try: new = metadata(i)[1]
            except Exception as e: print(f'{i}: {e}'); new = True
            if new: print(f'{n}/{len(ids)} {i}', flush=True); time.sleep(1)
        return
    todo = o.dates or [d for d, v in sorted(local.items(), key=lambda x: -x[1]['loved']) if not os.path.exists(os.path.join(LIB, v['id'], 'done.json'))]
    if not o.dates and not o.all: todo = todo[:o.count]
    if not todo: return print('Nothing to do. Give a date, --count or --all.')
    bad = 0
    for n, d in enumerate(todo, 1):
        if d not in local: print(f'{d}: no downloadable tape'); continue
        if os.statvfs(DATA).f_bavail * os.statvfs(DATA).f_frsize < 20e9: sys.exit('Less than 20 GB free, so stopping.')
        print(f'{n}/{len(todo)} {d} {local[d]["id"]}', flush=True)
        try: how = get(local[d]['id'], o.originals); bad = 0
        except Exception as e:
            how = f'failed: {e}'; bad += 1
            if bad == 3: sys.exit('Three in a row failed. The Archive is down or wants us to slow down. Try again tomorrow.')
        print('   ' + how, flush=True)
        if how != 'here': time.sleep(10)

if __name__ == '__main__': main()
