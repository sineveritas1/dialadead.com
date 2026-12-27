#!/usr/bin/env python3
"""Regenerates history/ (Grateful Dead background for the /mcp history tool).

Copies only Wikipedia (CC BY-SA). Not the Fandom wiki: its song pages are pasted
lyrics, which that wiki's license can't cover. Every article keeps its
source link, license and revision, as the license requires. Copyrighted sites are
linked, never copied: history/links.json holds only essay titles, addresses and the
show dates named in the titles, from the blogs' own public feeds.

  python3 build_history.py            # fetch (resumes from .history_cache.json), write
  python3 build_history.py --offline  # rewrite history/ from the cache only
  rm .history_cache.json              # before a refresh, or old text is reused

Needs: pip install mwparserfromhell. One request at a time, and it waits as long as the
server asks. Don't parallelise: Wikipedia throttles quickly. Not part of the served site.
"""
import json, math, os, re, shutil, sys, time, urllib.error, urllib.parse, urllib.request
from collections import Counter

CACHE = '.history_cache.json'
UA = 'grateful-dead-history-index/1.0 (one request at a time)'
WIKI = dict(api='https://en.wikipedia.org/w/api.php', page='https://en.wikipedia.org/wiki/', name='Wikipedia', lic='CC BY-SA 4.0')
SKIP_CATS = re.compile(r'album covers|tribute|Dead & Company', re.I)
EXTRA = '''Acid Tests|Merry Pranksters|Ken Kesey|Neal Cassady|Haight-Ashbury|Human Be-In|Summer of Love|Trips Festival
Owsley Stanley|Bill Graham (promoter)|Robert Hunter (lyricist)|John Perry Barlow|Betty Cantor-Jackson|Dan Healy (soundman)|Dick Latvala|David Lemieux (archivist)|Rock Scully|Mickey Hart|Bruce Hornsby|Ned Lagin
Wall of Sound (Grateful Dead)|Alembic Inc|Deadhead|Shakedown Street|Steal Your Face|Taper (concert)|Live Music Archive|Jam band|Rhythm Devils|Seastones|Playing in the Band
Fillmore West|Fillmore East|The Fillmore|Winterland Ballroom|Avalon Ballroom|Carousel Ballroom|Barton Hall|Red Rocks Amphitheatre|Hampton Coliseum|Capitol Theatre (Port Chester, New York)|Oakland Coliseum Arena|Madison Square Garden|Greek Theatre (Berkeley)|Frost Amphitheater|Shoreline Amphitheatre|Alpine Valley Music Theatre|Soldier Field|Matrix (club)|Great American Music Hall
Woodstock|Monterey International Pop Festival|Altamont Free Concert|Summer Jam at Watkins Glen|Festival Express|Bickershaw Festival|Hollywood Festival|Sunshine Daydream|Fare Thee Well: Celebrating 50 Years of the Grateful Dead
Jerry Garcia Band|Legion of Mary (band)|Old & In the Way|New Riders of the Purple Sage|Kingfish (band)|Bobby and the Midnites|RatDog|Phil Lesh and Friends|The Other Ones|The Dead (band)|Furthur (band)|Dead & Company
Wolf (guitar)|Tiger (guitar)|Rosebud (guitar)|Rick Griffin|Stanley Mouse|Alton Kelley|The Deadhead's Taping Compendium|DeadBase
Spectrum (arena)|Nassau Veterans Memorial Coliseum|Boston Garden|Omni Coliseum|Henry J. Kaiser Convention Center|Capital Centre (Landover, Maryland)|Cal Expo|Amica Mutual Pavilion|The Warfield|Berkeley Community Theatre|PeoplesBank Arena|Giants Stadium|Meadowlands Arena|Sam Boyd Stadium|Family Dog Productions|Boch Center|Long Beach Convention and Entertainment Center|Uptown Theatre (Chicago)|DCU Center|Ruoff Music Center|MVP Arena|Robert F. Kennedy Memorial Stadium|Charlotte Coliseum|Richfield Coliseum|McNichols Sports Arena|Allstate Arena|Ventura County Fair|Autzen Stadium|FivePoint Amphitheatre|Auditorium Theatre|Veterans Memorial Coliseum (New Haven)|Mesa Amphitheatre|Compton Terrace|Civic Arena (Pittsburgh)|Capitol Theatre (Passaic, New Jersey)|Cross Insurance Arena|The Palace of Auburn Hills|Shrine Auditorium|Kiel Auditorium|Palladium (New York City)|Academy of Music (New York City)|Rochester Community War Memorial|Fox Theatre (Atlanta)|Greensboro Coliseum|Rainbow Theatre|Bill Graham Civic Auditorium|Fox Theatre (St. Louis)|Roosevelt Stadium|CFG Bank Arena|MassMutual Center|Alliant Energy Center|Merriweather Post Pavilion|Hult Center for the Performing Arts|Miami Arena|Pauley Pavilion|Orpheum Theatre (San Francisco)|Radio City Music Hall|Los Angeles Memorial Sports Arena|Memorial Stadium (Seattle)|Stanley Theatre (Jersey City)|Benedum Center|Kinetic Playground|Swing Auditorium|Hollywood Palladium|Paramount Theatre (Seattle)|Memorial Hall (Kansas City, Kansas)|William & Mary Hall|Cameron Indoor Stadium|Freedom Hall|JMA Wireless Dome|Saratoga Performing Arts Center|Richmond Coliseum|WeatherTech Raceway Laguna Seca|Kia Forum|Highmark Stadium (New York)|Buckeye Lake Music Center|Golden Gate Park|Boston Tea Party (concert venue)|The Warehouse (New Orleans)|Manhattan Center|Hofheinz Pavilion|Wembley Arena|Lyceum Theatre, London|Olympia (Paris)|Tivoli Concert Hall|Concertgebouw|Jahrhunderthalle|Giza pyramid complex|Folsom Field|Veneta, Oregon|Oregon Country Fair|Springer's Inn|JFK Stadium|John F. Kennedy Stadium|Three Rivers Stadium|Foxboro Stadium|Telluride, Colorado|Harpur College|Roseland Theater|Electric Factory|Whisky a Go Go|Longshoreman's Hall|California Hall (San Francisco)|Straight Theater|Cow Palace|Pacific Coliseum|Watkins Glen International|Bethel Woods Center for the Arts|Las Vegas Sphere|Sphere (venue)
Carolyn Garcia|Merl Saunders|David Grisman|Dennis McNally|Blair Jackson|Steve Parish|Sam Cutler|Wavy Gravy|Herb Greene|Jim Marshall (photographer)|David Gans|Gary Lambert|David Nelson (musician)|John Dawson (musician)|Branford Marsalis|Hamza El Din|Vassar Clements|Peter Rowan|Howard Wales|Melvin Seals|Tom Fogerty|Doug Irwin|Rick Turner (luthier)|Ron Wickersham|Bob Matthews (sound engineer)|Phil Garris|Gerrit Graham|Eric Andersen|Jorma Kaukonen|Janis Joplin|Jefferson Airplane|Quicksilver Messenger Service|Big Brother and the Holding Company|The Allman Brothers Band|Bob Dylan and the Grateful Dead 1987 Tour|Neil Young|David Crosby|Ornette Coleman|Baba Olatunji|Zakir Hussain (musician)|Airto Moreira|Flora Purim|Steve Kimock|Rob Barraco|Warren Haynes|John Mayer|Trey Anastasio|Oteil Burbridge|Jay Lane|Phish|Widespread Panic|String Cheese Incident|Bill Walton|Tipper Gore|Al Franken|Bill Kreutzmann|Augustus Owsley Stanley|Timothy Leary|The Electric Kool-Aid Acid Test|Hells Angels|Diggers (theater)|Family Dog|Stewart Brand|The WELL|Electronic Frontier Foundation|Rex Foundation|Seva Foundation|Lithuania men's national basketball team|Cherry Garcia|Tie-dye|Dancing bears|Bootleg recording|Etree|Audience recording|Soundboard recording|Psychedelic rock|San Francisco sound|Psychedelic music|Improvisation|Modulus Guitars|Alembic|Meyer Sound Laboratories|McIntosh Laboratory|Nudie Cohn|Rolling Thunder (person)|Rolling Thunder (Mickey Hart album)|Garcia (album)|Reflections (Jerry Garcia album)|Cats Under the Stars|Run for the Roses (album)|Compliments (album)|Kingfish (album)|Heaven Help the Fool|Diga Rhythm Band|Planet Drum|Hooteroll?|Live at Keystone|Old & In the Way (album)|Jerry Garcia Acoustic Band|Garcia/Grisman|Shady Grove (Jerry Garcia and David Grisman album)|Dick's Picks|Dave's Picks|Road Trips (series)|Dick's Picks Volume 1|Dick's Picks Volume 4|Dick's Picks Volume 8|Dick's Picks Volume 21|Digital Download Series|View from the Vault|Grateful Dead Download Series|Kennedy Center Honors|Rock and Roll Hall of Fame|Deadwood|Skeleton Key: A Dictionary for Deadheads|A Long Strange Trip: The Inside History of the Grateful Dead|Searching for the Sound|Deal: My Three Decades of Drumming, Dreams, and Drugs with the Grateful Dead|The Golden Road (magazine)|Dupree's Diamond News|Unbroken Chain (magazine)
Unbroken Chain|Johnny B. Goode|Little Red Rooster|Wang Dang Doodle|Spoonful|Smokestack Lightning|Big Boss Man (song)|Me and Bobby McGee|Knockin' on Heaven's Door|All Along the Watchtower|See See Rider|Gimme Some Lovin'|Goin' Down the Road Feeling Bad|New Minglewood Blues|Viola Lee Blues|Minglewood Blues|Peggy-O|Not Fade Away|La Bamba (song)|Hey Jude|Hey Bo Diddley|Who Do You Love? (Bo Diddley song)|Bo Diddley (song)|I'm a King Bee|I'm a Man (Bo Diddley song)|Lucy in the Sky with Diamonds|Tomorrow Never Knows|Rain (Beatles song)|Revolution (Beatles song)|Blackbird (Beatles song)|Dear Prudence|Day Tripper|Why Don't We Do It in the Road?|Get Back|Gloria (Them song)|Louie Louie|Werewolves of London|The Weight|Maggie's Farm|Desolation Row|Ballad of a Thin Man|Stuck Inside of Mobile with the Memphis Blues Again|Just Like Tom Thumb's Blues|Visions of Johanna|She Belongs to Me|Quinn the Eskimo (Mighty Quinn)|Black Muddy River|Ripple (song)|Attics of My Life|It's All Too Much|Let It Be Me (The Everly Brothers song)|Wake Up Little Susie|Hey Pocky A-Way|Midnight Hour|Good Golly, Miss Molly|Devil with a Blue Dress On|Oh Boy! (The Crickets song)|That'll Be the Day|Peggy Sue|Smokestack Lightnin'|It's a Man's Man's Man's World|Hard to Handle|King Bee|Sing Me Back Home|Green, Green Grass of Home|Okie from Muskogee|Silver Threads and Golden Needles|Long Black Veil|Oh Babe, It Ain't No Lie|Cold Rain and Snow|Jack-A-Roe|Take Me to the River (song)|Tell Mama|Walkin' the Dog|Walking Blues|Rollin' and Tumblin'|Katie Mae|Ain't It Crazy|The Rub|C.C. Rider|Nobody's Fault but Mine|Swing Low, Sweet Chariot|Cocaine Blues|Matilda (calypso song)|Take a Step Back|Matilda Mother|Broken Arrow (Robbie Robertson song)|Wicked Messenger|Knock on Wood|Ol' Slew Foot|Slewfoot|Bird Song|Deal (Grateful Dead song)|Loser (Grateful Dead song)|To Lay Me Down|Row Jimmy|Here Comes Sunshine|China Doll (song)|Ship of Fools (Grateful Dead song)|Help on the Way|Slipknot!|Blues for Allah (song)|Fire on the Mountain|Lady with a Fan|Terrapin Station (song)|I Will Take You Home|Just a Little Light|Hell in a Bucket|Tennessee Jed|Ramble On Rose|He's Gone (Grateful Dead song)|Brown-Eyed Women|Greatest Story Ever Told (song)|Looks Like Rain|The Eleven|Viola Lee|New Potato Caboose|Doin' That Rag|Cosmic Charlie|Easy Wind|High Time (Grateful Dead song)|Till the Morning Comes|Operator (Grateful Dead song)'''.replace('\n', '|').split('|')

def load():
    try: return json.load(open(CACHE))
    except FileNotFoundError: return {'titles': {}, 'art': {}}
def save(c):
    with open(CACHE + '.tmp', 'w') as f: json.dump(c, f)
    os.replace(CACHE + '.tmp', CACHE)

def api(**p):
    p.update(format='json', formatversion=2)
    url = WIKI['api'] + '?' + urllib.parse.urlencode(p)
    for i in range(8):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=30))
            time.sleep(1.2); return r
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503): raise
            w = e.headers.get('Retry-After') or ''
            w = min(int(w) if w.isdigit() else 10 * (i + 1), 120)
        except (urllib.error.URLError, TimeoutError): w = 10
        print(f'  waiting {w}s', flush=True); time.sleep(w)
    sys.exit('still throttled; run again later, progress is saved')

def titles(c):
    if 'wikipedia' not in c['titles']:
        seen, todo, out = {'Grateful Dead'}, [('Grateful Dead', 0)], []
        while todo:
            cat, depth = todo.pop(0)
            for m in api(action='query', list='categorymembers', cmtitle='Category:' + cat, cmlimit=500, cmtype='page|subcat')['query']['categorymembers']:
                t = m['title']
                if m['ns'] == 0: out.append(t)
                elif m['ns'] == 14:
                    t = t.split(':', 1)[1]
                    if depth < 2 and t not in seen and not SKIP_CATS.search(t): seen.add(t); todo.append((t, depth + 1))
        c['titles']['wikipedia'] = list(dict.fromkeys(out + EXTRA)); save(c)

def fetch(c):
    rooms = [l.rstrip('\n').split('|')[-1] for l in open('venues.txt', encoding='utf-8') if l.strip() and l[0] != '#']
    c['titles']['wikipedia'] = list(dict.fromkeys(c['titles']['wikipedia'] + [r for r in rooms if r]))
    # Special:Export is Wikipedia's own bulk download: 60 articles a request instead of one.
    import xml.etree.ElementTree as ET
    want = [t for t in c['titles']['wikipedia'] if 'wikipedia|' + t not in c['art']]
    for _ in range(2):                                        # second pass follows redirects
        again = []
        for i in range(0, len(want), 60):
            data = urllib.parse.urlencode({'pages': '\n'.join(want[i:i + 60]), 'curonly': 1}).encode()
            req = urllib.request.Request('https://en.wikipedia.org/wiki/Special:Export', data=data, headers={'User-Agent': UA})
            root = ET.fromstring(urllib.request.urlopen(req, timeout=60).read()); time.sleep(3)
            for p in root.findall('{*}page'):
                t, raw = p.findtext('{*}title'), p.findtext('{*}revision/{*}text') or ''
                m = re.match(r'(?i)\s*#redirect\s*\[\[([^\]|#]+)', raw)
                if m: c.setdefault('redir', {})[t] = m[1].strip(); again.append(m[1].strip()); continue
                c['art']['wikipedia|' + t] = None if re.search(r'(?i)\{\{\s*(disambig|hndis|surname)', raw) else {
                    'title': t, 'text': wiki_text(raw), 'rev': int(p.findtext('{*}revision/{*}id')),
                    'box': (re.findall(r'(?i)\{\{\s*infobox[ _]+([a-z ]+)', raw) or [''])[0].strip().lower(),
                    'c': re.findall(r'(?i)\[\[Category:([^\]|]+)', raw),
                    # what it links to, as [article, words shown], for the cross-links on /connections
                    'l': list(dict.fromkeys((x[0].strip(), (x[1] or x[0]).strip()) for x in re.findall(r'\[\[([^\]|#:]+)(?:#[^\]|]*)?(?:\|([^\]|]+))?\]\]', raw)))}
            save(c); print(f'  {i + len(want[i:i + 60])}/{len(want)}', flush=True)
        want = [t for t in dict.fromkeys(again) if 'wikipedia|' + t not in c['art']]

def wiki_text(raw):
    """Wikitext -> plain text with '== Heading ==' lines. pip install mwparserfromhell"""
    import mwparserfromhell as mw
    raw = re.sub(r'(?is)<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>|<gallery.*?</gallery>|<math.*?</math>|<timeline.*?</timeline>', '', raw)
    code = mw.parse(raw)
    for n in code.filter_tags(matches=lambda n: str(n.tag).lower() in ('table', 'ref')):
        try: code.remove(n)
        except ValueError: pass
    for n in code.filter_wikilinks(matches=lambda n: re.match(r'(?i)\s*(file|image|category):', str(n.title))):
        try: code.remove(n)
        except ValueError: pass
    arg = lambda t, i: str(t.get(i).value).strip() if t.has(i) else ''
    for t in code.filter_templates():
        k, s = str(t.name).strip().lower().replace('_', ' '), ''
        if k in ('convert', 'cvt'): s = f'{arg(t, 1)} {arg(t, 2)}'
        elif k in ('nowrap', 'nobr', 'em', 'visible anchor', 'small', 'song', "'", 'not a typo'): s = arg(t, 1)
        elif k in ('lang', 'transl'): s = arg(t, 2)
        elif k in ('quote', 'blockquote', 'cquote', 'quotation', 'quote box'): s = arg(t, 1) or arg(t, 'text') or arg(t, 'quote')
        elif k in ('snd', 'spnd', 'spaced ndash', 'ndash', 'spaced en dash'): s = ' \u2013 '
        elif k == 'track listing':
            s = '\n'.join(f'{i}. {re.sub(chr(34), "", arg(t, f"title{i}"))}' + (f' ({arg(t, f"writer{i}")})' if arg(t, f'writer{i}') else '') for i in range(1, 60) if arg(t, f'title{i}'))
        elif k in ("'s", "'"): s = "'s"
        try: code.replace(t, s)
        except ValueError: pass
    t = str(mw.parse(str(code)).strip_code(normalize=True, collapse=True, keep_template_params=False)) if '=' not in str(code) else ''
    if not t:                                                 # strip_code drops the '=' marks, so go heading by heading
        out = []
        for part in re.split(r'(?m)^(={2,6}[^=\n].*?={2,6})\s*$', str(code)):
            m = re.match(r'^(=+)\s*(.*?)\s*=+$', part)
            out.append(f'{m[1]} {mw.parse(m[2]).strip_code().strip()} {m[1]}' if m else mw.parse(part).strip_code(normalize=True, collapse=True))
        t = '\n'.join(out)
    t = re.sub(r"\(\s*[;,]?\s*\)|'{2,}|__\w+__", '', t)
    return re.sub(r'[ \t]{2,}', ' ', re.sub(r' +([,.;])', r'\1', t)).strip()

BLOGS = {'Grateful Dead Guide': 'https://deadessays.blogspot.com', 'Lost Live Dead': 'https://lostlivedead.blogspot.com',
         'Grateful Dead Sources': 'https://deadsources.blogspot.com', "Jerry Garcia's Middle Finger": 'https://jgmf.blogspot.com',
         "Jerry Garcia's Brokendown Palaces": 'https://jerrygarciasbrokendownpalaces.blogspot.com',
         "Hooterollin' Around": 'https://hooterollin.blogspot.com', 'Grateful Dead Listening Guide': 'https://www.deadlistening.com'}
MON = {m: i + 1 for i, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}
def dates(t):
    out = []
    y2 = lambda y: int(y) if len(y) == 4 else 1900 + int(y)
    for m, d, y in re.findall(r'\b(\d{1,2})[/.-](\d{1,2})[/.-]((?:19)?\d\d)\b', t): out.append((y2(y), int(m), int(d)))
    for m, d, d2, y in re.findall(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2})(?:\s*[-\u2013&]\s*(\d{1,2}))?,? (19\d\d)\b', t, re.I):
        out += [(int(y), MON[m.lower()], x) for x in range(int(d), min(int(d2 or d), 31) + 1)]
    return sorted({f'{y}-{m:02d}-{d:02d}' for y, m, d in out if 1965 <= y <= 1995 and 1 <= m <= 12 and 1 <= d <= 31})
def links():
    out = []
    for name, base in BLOGS.items():
        i = 1
        while True:
            q = f'{base}/feeds/posts/summary?alt=json&max-results=150&start-index={i}'
            f = json.load(urllib.request.urlopen(urllib.request.Request(q, headers={'User-Agent': UA}), timeout=40))['feed']
            es = f.get('entry', [])
            for e in es:
                t = ' '.join(e['title']['$t'].split()); u = next(l['href'] for l in e['link'] if l['rel'] == 'alternate')
                if len(t) > 7 and not re.search(r'(?i)kickstarter|pledges|surveillance society|encyclopedia of jerry garcia music venues', t): out.append({'title': t, 'url': u, 'site': name, 'dates': dates(t)})
            i += len(es); time.sleep(1)
            if not es or i > int(f['openSearch$totalResults']['$t']): break
    return out

DROP = re.compile(r'^(references|external links|see also|notes|further reading|sources|bibliography|citations|charts?|certifications|footnotes|navigation|gallery)$', re.I)
def clean(text):
    """Drops link/reference sections; keeps '== Heading ==' lines."""
    out, skip = [], 0
    for line in text.split('\n'):
        m = re.match(r'^(=+)\s*(.*?)\s*=+$', line.strip())
        if m:
            n = len(m[1])
            if skip and n > skip: continue
            skip = n if DROP.match(m[2]) else 0
            if not skip: out.append(f'== {m[2]} ==')
        elif not skip: out.append(line.strip())
    t = re.sub(r'\n{2,}', '\n', '\n'.join(out)).strip()
    t = re.sub(r'''(?<!\w)("[A-Z][^"\n]{2,40}[a-z]')(?=[.,;)])''', r'\1"', t)          # a quote template that got dropped: "Truckin'.
    return re.sub(r'(== [^\n]+ ==\n)(?=== |\Z)', '', t + '\n').strip()   # headings left empty

def kind(a):
    """Which shelf of /connections an article goes on."""
    b, c, t = a.get('box', ''), ' | '.join(a.get('c', [])).lower(), a['title']
    if re.search(r'\d births|\bdeaths\b|living people', c) and 'album' not in b: return 'person'
    if re.search('venue|stadium|arena|theat', b): return 'place'
    if re.search('album|single|song|standard', b) or re.search(r'\bsongs\b|\balbums\b', c):
        return 'song' if (re.search('song|single|standard', b) or re.search(r'\bsongs\b', c)) and 'album' not in b and '(album)' not in t else 'album'
    if re.search('venue|stadium|arena|theat|building|nrhp|park|settlement', b) or re.search(r'music venues|sports venues|nightclubs|theatres in|arenas in|stadiums', c): return 'place'
    if re.search('film|television|book|magazine|newspaper', b) or re.search(r'\bfilms\b|\bbooks\b|magazines|television series|documentar|video albums', c): return 'media'
    if re.search('festival|concert|event|tour', b) or re.search(r'festivals|concerts|\bevents\b|concert tours|in san francisco', c): return 'event'
    if re.search('musical|band', b) or re.search(r'musical groups|rock groups|musical quartets|bands', c): return 'band'
    return 'culture'

def words(s):
    """Search words, space-separated. Same splitting as words() in functions/_history.js; change both.
    Done here because Cloudflare's free plan allows only ~10ms of CPU per request."""
    w = [x for x in re.split(r'[^a-z0-9]+', re.sub(r"['\u2019]", '', s.lower())) if x]
    return ' ' + ' '.join(dict.fromkeys(re.sub(r'(?:ing|ed|es|s)$', '', x) if len(x) > 4 else x for x in w)) + ' '

def write(c):
    shutil.rmtree('history', ignore_errors=True); os.makedirs('history')
    index, seen, off = [], set(), []
    slugof = lambda t: re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')[:70]
    redir = c.get('redir', {}); have = {a['title'] for a in c['art'].values() if a}
    toks = lambda s: re.findall(r'[a-z][a-z0-9]{2,}', s.lower().replace("'", '').replace('\u2019', ''))
    bags = {k: Counter(toks(clean(a['text']))) for k, a in c['art'].items() if a}
    df = Counter(w for b in bags.values() for w in b)
    def terms(k):
        b = bags[k]; n = math.log(len(bags))
        return ' '.join(w for w, _ in sorted(((w, (1 + math.log(f)) * (n - math.log(df[w]))) for w, f in b.items() if f > 1 and df[w] < len(bags) * .4), key=lambda x: (-x[1], x[0]))[:45])
    for k, a in c['art'].items():
        if not a: continue
        text = clean(a['text'])
        if len(text) < 300 or a['title'] in seen: continue
        seen.add(a['title'])
        if not re.search(r'grateful dead|jerry garcia|deadhead', text, re.I): off.append(a['title']); continue
        slug = slugof(a['title'])
        while any(e['id'] == slug for e in index): slug += '-2'
        meta = {'id': slug, 'title': a['title'], 'source': WIKI['name'], 'license': WIKI['lic'],
                'url': WIKI['page'] + urllib.parse.quote(a['title'].replace(' ', '_'), safe="/:(),!'&")}
        with open(f'history/{slug}.json', 'w') as f:
            json.dump({**meta, 'revision': a['rev'], 'changes': 'Plain text; tables, images and reference lists removed.', 'kind': kind(a), 'aka': [x for x, y in redir.items() if y == a['title']], 'text': text,
                       'links': {w: slugof(t2) for t, w in a.get('l', []) for t2 in [redir.get(t[:1].upper() + t[1:], t[:1].upper() + t[1:])] if t2 in have and w in text}}, f, ensure_ascii=False)
        intro = text.split('\n==')[0].replace('\n', ' ')
        name = re.sub(r'\(.*?\)', '', a['title'])
        index.append({'id': slug, 'title': a['title'], 'chars': len(text), 't': words(name),
                      'len': len([w for w in re.split(r"[^\w'\u2019]+", name) if w and w.lower() not in ('the', 'a', 'of', 'and')]) or 1,
                      'h': words(' '.join(re.findall(r'^== (.+) ==$', text, re.M)[:30])), 'i': words(intro[:300]), 'b': words(terms(k))})
    index.sort(key=lambda e: e['title'].lower())
    with open('history/index.json', 'w') as f: json.dump(index, f, ensure_ascii=False, separators=(',', ':'))
    with open('history/links.json', 'w') as f: json.dump([{**l, 't': words(l['title'])} for l in c.get('links', [])], f, ensure_ascii=False, separators=(',', ':'))
    print(f'wrote {len(c.get("links", []))} links')
    print(f'wrote {len(index)} articles, {sum(e["chars"] for e in index):,} characters; off-topic, dropped: {off}')

if __name__ == '__main__':
    c = load()
    if '--offline' not in sys.argv:
        if 'links' not in c: c['links'] = links(); save(c)
        titles(c); fetch(c)
    write(c)
