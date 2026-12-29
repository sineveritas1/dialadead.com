#!/usr/bin/env python3
"""
ping_search.py — tells search engines which pages changed, through IndexNow (Bing and others; not Google).

Run by .github/workflows/search-ping.yml after a merge to main. The key is public by design: it only proves
that whoever sends the list can also put a file on dialadead.com. Not part of the served site.

  python3 ping_search.py --dry-run     what the last commit would send
  python3 ping_search.py --all         every page in sitemap.xml
"""
import glob, json, re, subprocess, sys, time, urllib.error, urllib.request

HOST = 'dialadead.com'; SITE = f'https://{HOST}'
KEY = next(f[:-4] for f in glob.glob('*.txt') if re.fullmatch(r'[0-9a-f]{32}\.txt', f))
git = lambda *a: subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout
url = lambda f: SITE + ('/' if f == 'index.html' else '/' + f[:-5])
plain = lambda h: re.sub(r'pages\.css\?v=\d+', '', h)     # a new stylesheet number is not a new page

def changed():
    live = set(re.findall(r'<loc>(.*?)</loc>', open('sitemap.xml').read())); out = []
    rows = [r.split('\t') for r in git('diff', '--name-status', '--no-renames', 'HEAD^1', 'HEAD').splitlines()]
    if ['A', KEY + '.txt'] in rows: return sorted(live)    # first time: introduce the whole site
    for st, f in rows:
        if not f.endswith('.html'): continue
        if st == 'D': out.append(url(f))
        elif url(f) in live and (st == 'A' or plain(git('show', f'HEAD^1:{f}')) != plain(open(f).read())): out.append(url(f))
    return out

urls = sorted(re.findall(r'<loc>(.*?)</loc>', open('sitemap.xml').read())) if '--all' in sys.argv else changed()
print(len(urls), 'pages', urls[:5])
if urls and '--dry-run' not in sys.argv:
    for i in range(0, len(urls), 10000):                   # the most one request may hold
        body = json.dumps({'host': HOST, 'key': KEY, 'keyLocation': f'{SITE}/{KEY}.txt', 'urlList': urls[i:i + 10000]}).encode()
        ask = urllib.request.Request('https://api.indexnow.org/indexnow', body, {'Content-Type': 'application/json; charset=utf-8'})
        for wait in (30, 60, 120, 0):                      # 403 until they have read a new key file, 429 when busy
            try: print('IndexNow answered', urllib.request.urlopen(ask, timeout=60).status); break   # 200 or 202 is a yes
            except urllib.error.HTTPError as e:
                if e.code not in (403, 429) or not wait: raise
                print('IndexNow answered', e.code, 'trying again in', wait, 's'); time.sleep(wait)
