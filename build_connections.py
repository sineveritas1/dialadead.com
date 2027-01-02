"""
build_connections.py — the readable side of history/: /connections, /connections/<topic>, /connections/essays, /venues, /venue/<name>.

Run by build_pages.py; not run on its own. The idea is one page per thing, joined to our own data:

    a song      its story goes on /song/<name>, above the dates
    a room      its story goes on /venue/<name>, with every night there
    the rest    people, bands, records, events, books, culture on /connections/<topic>

Text comes from history/ (Wikipedia, CC BY-SA 4.0: every page keeps the source link, the licence
and a note of what we changed). A subject that isn't mainly about the Dead (Woodstock, Madison
Square Garden) shows only its opening and the paragraphs that mention them. Essays elsewhere are
listed by title and linked, never copied. Every date in the text that we have a tape for becomes a
link to that night, which is the part Wikipedia can't do.
"""
import json, os, re
import build_hotline as hotline, build_cornell as cornell
from collections import defaultdict
from datetime import date
from html import escape

esc = lambda s: escape(str(s), quote=True)
MONTHS = 'January February March April May June July August September October November December'.split()
DEAD = re.compile(r"grateful dead|(?-i:\b[Tt]he Dead\b|\bDead's\b)|deadhead|garcia|\bweir\b|\blesh\b|kreutzmann|mickey hart|pigpen|mydland|godchaux|welnick|constanten|robert hunter|barlow", re.I)
SHELVES = [('people', 'PEOPLE', 'The band, the crew, the writers and the friends'), ('bands', 'BANDS', 'Side projects, offshoots and bands they shared stages with'),
           ('records', 'RECORDS', 'Studio albums, live releases and box sets'), ('events', 'EVENTS AND TOURS', 'The nights and scenes everyone talks about'),
           ('media', 'FILMS, BOOKS AND MAGAZINES', 'To watch and read'), ('culture', 'SOUND, GEAR AND CULTURE', 'Guitars, tapes, art, tie-dye and the parking lot'),
           ('covers', 'MORE SONGS', 'Songs with a story that are not on our song list')]
KIND = {'person': 'people', 'band': 'bands', 'album': 'records', 'event': 'events', 'place': 'culture', 'media': 'media', 'culture': 'culture', 'song': 'covers'}
# Where the source's own category puts something on the wrong shelf.
FIX = {'deadhead': 'culture', 'jefferson-airplane': 'bands', 'san-francisco-sound': 'culture', 'rex-foundation': 'culture', 'merry-pranksters': 'culture', 'death-of-jason-callahan': 'events',
       'reunions-of-the-grateful-dead': 'bands', 'jam-band': 'culture', 'freaks-and-geeks': 'media', 'haight-ashbury': 'culture', 'relix': 'media', 'terrapin-part-1': 'records'}
LABEL = {'people': 'person', 'bands': 'band', 'records': 'record', 'events': 'event', 'media': 'film or book', 'culture': 'culture', 'covers': 'song'}
# Core reading, shown first on /connections.
START = ['cornell-77', 'grateful-dead', 'jerry-garcia', 'wall-of-sound-grateful-dead', 'deadhead', 'ron-pigpen-mckernan', 'owsley-stanley', 'acid-tests', 'europe-72', 'robert-hunter-lyricist', 'taper-concert']
# Years in the band, from the articles themselves: [(from, to), ...] matched to nights on tape.
TENURE = {
    'jerry-garcia': [('1965-01-01', '1995-12-31')], 'bob-weir': [('1965-01-01', '1995-12-31')], 'phil-lesh': [('1965-06-01', '1995-12-31')],
    'bill-kreutzmann': [('1965-01-01', '1995-12-31')], 'ron-pigpen-mckernan': [('1965-01-01', '1972-06-17')],
    'mickey-hart': [('1967-09-29', '1971-02-18'), ('1974-10-20', '1974-10-20'), ('1975-03-23', '1995-12-31')],
    'tom-constanten': [('1968-11-23', '1970-01-30')], 'keith-godchaux': [('1971-10-19', '1979-02-17')], 'donna-jean-godchaux': [('1972-03-25', '1979-02-17')],
    'brent-mydland': [('1979-04-22', '1990-07-23')], 'vince-welnick': [('1990-09-07', '1995-12-31')], 'bruce-hornsby': []}
ERAS = [('1965–1967', 'The Warlocks to the Haight', '1965-01-01', '1967-12-31', 'Five players out of Palo Alto, the Acid Tests, free shows in the park and a first album. Pigpen fronts the blues.', ['acid-tests', 'haight-ashbury', 'ron-pigpen-mckernan', 'the-grateful-dead-album']),
        ('1968–1970', 'Primal Dead', '1968-01-01', '1970-12-31', 'Two drummers and long suites that ran together. Live/Dead captures it. Then the turn to acoustic songs, with two studio records in one year.', ['live-dead', 'tom-constanten', 'workingman-s-dead', 'american-beauty-album']),
        ('1971–1974', 'Europe and the Wall', '1971-01-01', '1974-12-31', 'Keith and Donna join, Pigpen’s last tour is Europe ’72, and the sound system grows into the Wall of Sound. It ends with a run of shows billed as the last.', ['europe-72', 'keith-godchaux', 'wall-of-sound-grateful-dead', 'the-grateful-dead-movie']),
        ('1975–1979', 'The return', '1975-01-01', '1979-02-17', 'Four shows in 1975, then back on the road. Spring 1977 is many people’s favorite tour, and in 1978 they play beside the pyramids.', ['blues-for-allah', 'cornell-5-8-77', 'terrapin-station', 'rocking-the-cradle-egypt-1978']),
        ('1979–1986', 'Brent’s first years', '1979-02-18', '1986-12-31', 'Brent Mydland brings a new voice and organ. Acoustic sets return in 1980, and no studio album arrives for seven years.', ['brent-mydland', 'go-to-heaven', 'reckoning-grateful-dead-album', 'dead-set-album']),
        ('1987–1990', 'Touch of Grey', '1987-01-01', '1990-07-23', 'A hit single fills stadiums. The band plays some of its strongest late shows, up to Brent’s death in July 1990.', ['touch-of-grey', 'in-the-dark-grateful-dead-album', 'built-to-last', 'without-a-net']),
        ('1990–1995', 'The last years', '1990-07-24', '1995-12-31', 'Vince Welnick joins, with Bruce Hornsby beside him at first. The last show is Soldier Field, July 9, 1995. Jerry Garcia dies a month later.', ['vince-welnick', 'bruce-hornsby', 'infrared-roses', 'jerry-garcia'])]

def long_date(k):
    y, m, d = map(int, k.split('-')); return f'{MONTHS[m-1]} {d}, {y}'
def plural(n, w): return f'{n:,} {w}' + ('' if n == 1 else 's')
bare = lambda t: re.sub(r'\s*\((?!To Unl|Woman Smarter).*?\)$', '', t)

# ── Rooms ─────────────────────────────────────────────────────────────────────
def room_table():
    out = []
    for line in open('venues.txt', encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line[0] == '#': continue
        p = line.split('|'); out.append((p[0], p[1], re.compile('|'.join(p[2:-1]), re.I), p[-1]))
    return out
NOT_A_ROOM = re.compile(r'studio|^unknown|^various|^multiple|^$|recording|record plant|sound city|treats|beat club|radio luxembourg|snyder|rehersal|warfiled|\bbarn$|coliseum arean$|^kqed|^haight street$', re.I)

def rooms(shows, slug):
    """{slug: {name, city, wiki, dates}} with every spelling of a room folded together."""
    table, out, of = room_table(), {}, {}
    for d in sorted(shows):
        v, c = (' '.join(str(shows[d].get(k) or '').split()) for k in ('venue', 'city'))
        c = re.sub(r'\s+,', ',', c); c = {'Ithica, NY': 'Ithaca, NY', 'New York City, NY': 'New York, NY', 'NYC, NY': 'New York, NY', 'Chicago, Il': 'Chicago, IL'}.get(c, c)
        full = f'{v}, {c}'
        hit = next((t for t in table if t[2].search(full)), None)
        if hit: name, city, wiki = hit[0], hit[1], hit[3]
        elif NOT_A_ROOM.search(v): continue
        else: name, city, wiki = v, c, ''
        key = slug(f'{re.sub(r" [(].*", "", name)} {city.split(",")[0]}'.replace('Theater', 'Theatre'))
        r = out.setdefault(key, {'name': name, 'city': city, 'wiki': wiki, 'dates': []})
        r['dates'].append(d); of[d] = key
    return out, of

# ── Text ──────────────────────────────────────────────────────────────────────
MON = '|'.join(MONTHS)
DATE = re.compile(rf'\b({MON}) (\d{{1,2}}), (19[6-9]\d)\b|\b(\d{{1,2}}) ({MON}) (19[6-9]\d)\b|\b(\d{{1,2}})/(\d{{1,2}})/((?:19)?\d\d)\b')
NOT_A_SHOW = re.compile(r'(?:releas\w+|born|died|death|married|issued|published|recorded in studio|debuted on)[^.]{0,28}$', re.I)

def about_dead(s, at):
    """Is the sentence around this date about them? Other bands played these rooms on the same days."""
    a = max(s.rfind('. ', 0, at), s.rfind('\n', 0, at)) + 1; b = s.find('. ', at)
    return bool(DEAD.search(s[a:b if b > 0 else len(s)]))
# Nights a story is about but gives without a full date.
PIN = {'woodstock': ['1969-08-16'], 'summer-jam-at-watkins-glen': ['1973-07-27', '1973-07-28']}

def iso(m):
    if m[1]: y, mo, d = int(m[3]), MONTHS.index(m[1]) + 1, int(m[2])
    elif m[4]: y, mo, d = int(m[6]), MONTHS.index(m[5]) + 1, int(m[4])
    else: y, mo, d = int(m[9][-2:]) + 1900, int(m[7]), int(m[8])
    return f'{y}-{mo:02d}-{d:02d}'

class Connections:
    def __init__(self, shows, songs, slug, where):
        self.shows, self.songs, self.slug, self.where = shows, songs, slug, where
        self.art = {}
        for f in sorted(os.listdir('history')):
            if f not in ('index.json', 'links.json'):
                a = json.load(open(f'history/{f}', encoding='utf-8')); self.art[a['id']] = a
        self.essays = json.load(open('history/links.json', encoding='utf-8'))
        self.rooms, self.room_of = rooms(shows, slug)
        from build_songs import canon
        title = {t: i for i, a in self.art.items() for t in a.get('aka', []) + [a['title']]}
        self.path, self.song_art, self.room_art = {}, {}, {}
        for k, r in self.rooms.items():
            i = title.get(r['wiki'])
            if i and self.art[i].get('kind') in ('place', 'culture', 'event', 'band') and len(r['dates']) > 1 and i not in self.path and r['wiki'] != 'Woodstock':
                self.path[i] = f'/venue/{k}'; self.room_art[k] = i
        alt = {"Rain and Snow": 'Cold Rain and Snow', 'Good Morning, School Girl': 'Good Morning Little Schoolgirl', "The Bonnie Lass o' Fyvie": 'Peggy-O', 'Jack Monroe (song)': 'Jack-A-Roe', "See See Rider": 'C.C. Rider', 'Drums and Space': 'Drums'}
        for i, a in self.art.items():
            if a.get('kind') != 'song' or i in self.path: continue
            n = alt.get(a['title']) or canon(bare(a['title']))
            if n in songs and n not in self.song_art: self.path[i] = f'/song/{slug(n)}'; self.song_art[n] = i
        for i in self.art: self.path.setdefault(i, f'/connections/{i}')
        # A passing mention isn't a topic: a page needs the Dead in its opening or in two paragraphs.
        said = lambda a: sum(bool(DEAD.search(p)) for p in a['text'].split('\n'))
        for i in [i for i, a in self.art.items() if self.path[i].startswith('/connections/') and not self.mostly(a) and said(a) < 2]: del self.art[i], self.path[i]
        self.topics = [i for i in self.art if self.path[i].startswith('/connections/')]
        # Names safe to link anywhere: two words or more, or a quoted song title.
        self.names = {}
        for i, a in self.art.items():
            t = bare(a['title'])
            if len(t.split()) > 1 and len(t) > 7 and t != 'Grateful Dead': self.names[t] = i
        for n in songs: self.names.setdefault(f'"{n}"', '/song/' + slug(n))
        for i, a in self.art.items():
            if a.get('kind') == 'song': self.names[f'"{bare(a["title"])}"'] = i
        self.name_rx = re.compile('|'.join(re.escape(n) for n in sorted(self.names, key=len, reverse=True)))
        self.out = {i: self.targets(a) for i, a in self.art.items()}
        self.back = defaultdict(list)
        for i, ts in self.out.items():
            for t in ts: self.back[t].append(i)
        self.by_date, self.story_dates = defaultdict(list), {i: sorted({*self.dates_in(a['text'], not self.mostly(a)), *(d for d in PIN.get(i, []) if d in shows)}) for i, a in self.art.items()}
        for e in self.essays:
            for d in e['dates'] if not re.search(r'\b(JGB|OAITW|LOM|GASB|LOMF|NRPS|JGMS|Jerry Garcia Band|Legion of Mary|Old (?:and|&) In the Way)', e['title']) else (): self.by_date[d].append(e)
        self.records_of = defaultdict(list)                       # night -> live releases that draw on it
        for i, a in self.art.items():
            if a.get('kind') == 'album' and self.mostly(a):
                for d in self.story_dates[i]: self.records_of[d].append(i)

    def mostly(self, a):
        """Is this article about the Dead's world, or does it just mention them?"""
        ps = [p for p in a['text'].split('\n') if len(p) > 80 and p[:2] != '==']
        return not ps or bool(re.search(r'grateful dead|jerry garcia', ps[0], re.I)) or sum(bool(DEAD.search(p)) for p in ps) >= len(ps) * .4

    def dates_in(self, text, strict=False):
        return sorted({k for m in DATE.finditer(text) for k in [iso(m)] if k in self.shows and not NOT_A_SHOW.search(text[max(0, m.start() - 40):m.start()]) and (not strict or about_dead(text, m.start()))})

    def targets(self, a):
        t = {v for v in (a.get('links') or {}).values() if v in self.art}
        t |= {self.names[n] for n in self.name_rx.findall(a['text']) if not self.names[n].startswith('/')}
        t.discard(a['id']); return t

    def link_text(self, s, here, seen, strict=False):
        """Escapes a paragraph and links names (first time on the page) and nights we hold."""
        spots = []
        for m in DATE.finditer(s):
            k = iso(m)
            if k in self.shows and not NOT_A_SHOW.search(s[max(0, m.start() - 40):m.start()]) and (not strict or about_dead(s, m.start())): spots.append((m.start(), m.end(), f'/show/{k}'))
        words = {w: self.path[v] for w, v in here.get('links', {}).items() if v in self.path and len(w) > 3}
        rx = [self.name_rx] + ([re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True)) + r')(?!\w)')] if words else [])
        for r in rx[::-1]:
            for m in r.finditer(s):
                w = m[0]; p = words.get(w)
                if not p: v = self.names.get(w, ''); p = v if v.startswith('/') else self.path.get(v)
                a, b = m.start(), m.end()
                if w[0] == '"' and w[-1] == '"': a, b = a + 1, b - 1
                elif (a and s[a-1].isalnum()) or s[b:b+1].isalnum(): continue
                if not p or p == self.path.get(here.get('id')) or p in seen or any(a < y and b > x for x, y, _ in spots): continue
                seen.add(p); spots.append((a, b, p))
        out, at = [], 0
        for a, b, p in sorted(spots): out += [esc(s[at:a]), f'<a href="{p}">{esc(s[a:b])}</a>']; at = b
        return ''.join(out) + esc(s[at:])

    def story(self, i, brief=False):
        """(opening html, folded sections html, was it cut?)"""
        a = self.art[i]; seen, secs, cur = set(), [('', [])], None
        for l in a['text'].split('\n'):
            m = re.match(r'^== (.+) ==$', l)
            if m: secs.append((m[1], []))
            elif l.strip(): secs[-1][1].append(l.strip())
        cut = not self.mostly(a)
        if cut:
            secs = [secs[0]] + [(h, [p for p in ps if DEAD.search(p)]) for h, ps in secs[1:]]
            secs[0] = ('', [p for n, p in enumerate(secs[0][1]) if n == 0 or DEAD.search(p)])
        def html(ps):
            out, li = [], []
            for p in ps + ['']:
                if p and len(p) < 110 and not re.search(r'[.!?:]["”)]?$', p): li.append(f'<li>{self.link_text(re.sub("^[*#•] *|^[0-9]+[.] ", "", p), a, seen, cut)}</li>'); continue
                if li: out.append(f'<ul>{"".join(li)}</ul>'); li = []
                if p: out.append(f'<p>{self.link_text(p, a, seen, cut)}</p>')
            return ''.join(out)
        lead = html(secs[0][1]) or ''
        body = [(h, html(ps)) for h, ps in secs[1:] if ps]
        if cut and body: folds = '<h2>WHERE THE DEAD COME IN</h2>' + ''.join(f'<h3>{esc(h)}</h3>{t}' for h, t in body)
        else: folds = ''.join(f'<details{" open" if n == 0 and not brief else ""}><summary>{esc(h)}</summary><div class="in">{t}</div></details>' for n, (h, t) in enumerate(body))
        return lead, folds, cut

    def credit(self, i, cut):
        a = self.art[i]
        did = 'We show only the opening and the parts about the Dead, as plain text, and added the links.' if cut else 'We turned it into plain text, left out tables and references, and added the links.'
        return (f'<p class="src">Story from <a href="{esc(a["url"])}">“{esc(a["title"])}” on Wikipedia</a>, by its contributors, under '
                f'<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. {did}</p>')

    def essays_for(self, words, n=8, dates=()):
        """Essays whose titles name this subject, or its nights."""
        ws = [w.lower() for w in words if len(w) > 3]
        hit = [e for e in self.essays if any(re.search(r'(?<!\w)' + re.escape(w) + r'(?!\w)', e['title'].lower().replace('’', "'")) for w in ws)]
        hit += [e for d in dates for e in self.by_date.get(d, []) if e not in hit]
        return hit[:n], len(hit)

    def essay_list(self, es, head='READ MORE ELSEWHERE'):
        if not es: return ''
        return f'<h2>{head}</h2><ul class="shows">' + ''.join(f'<li><a href="{esc(e["url"])}">{esc(e["title"])}</a> <span class="v">— {esc(e["site"])}</span></li>' for e in es) + '</ul>'

    def night(self, d):
        w = self.where(self.shows[d]); return f'<li><a href="/show/{d}">{long_date(d)}</a>' + (f' <span class="v">— {esc(w)}</span>' if w else '') + '</li>'

    def chips(self, ids, head='CONNECTED'):
        ids = [i for i in dict.fromkeys(ids)]
        if not ids: return ''
        return f'<h2>{head}</h2><div class="years">' + ''.join(f'<a href="{self.path[i]}">{esc(bare(self.art[i]["title"]))}</a>' for i in ids) + '</div>'

    def near(self, i, n=14):
        """Most connected first: linked both ways, then linked at all; big hubs rank lower."""
        both = self.out[i] | set(self.back[i])
        sc = lambda t: ((t in self.out[i]) + (i in self.out[t])) * 2 - len(self.back[t]) / 60
        return sorted((t for t in both if t != i), key=lambda t: (-sc(t), self.art[t]['title']))[:n]

    # ── Pages ──
    def shelf(self, i): return FIX.get(i) or KIND.get(self.art[i].get('kind'), 'culture')

    def topic_page(self, page, i, site):
        if i == hotline.ID: return hotline.html(page, self.chips(['grateful-dead-archive', 'deadhead', 'taper-concert', 'jerry-garcia']), site)
        if i == cornell.ID: return cornell.html(page, self.chips(['cornell-5-8-77', 'betty-cantor-jackson', 'may-1977-get-shown-the-light', 'taper-concert', 'grateful-dead']), site, self.songs, self.shows)
        a = self.art[i]; t = bare(a['title']); sh = self.shelf(i); label = next(x[1] for x in SHELVES if x[0] == sh)
        lead, folds, cut = self.story(i)
        body = [f'<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › <a href="/connections#{sh}">{esc(label.capitalize())}</a></div>', f'<h1>{esc(t)}</h1>', f'<div class="lead">{lead}</div>']
        nights = []
        if TENURE.get(i):
            nights = [d for d in sorted(self.shows) if any(x <= d <= y for x, y in TENURE[i])]
            short = lambda k: f'{MONTHS[int(k[5:7])-1][:3]} {int(k[8:])}, {k[:4]}'
            body.append(f'<div class="facts"><div><b>{len(nights):,}</b><span>nights on tape while in the band</span></div><div><b><a href="/show/{nights[0]}">{short(nights[0])}</a></b><span>first of them</span></div>'
                        f'<div><b><a href="/show/{nights[-1]}">{short(nights[-1])}</a></b><span>last of them</span></div></div>')
        ds = self.story_dates[i]
        if sh == 'records' and self.mostly(a):
            tracks = [n for n in self.songs if re.search(r'(?m)^(?:\d+\. )?"?' + re.escape(n) + r'"?(?: ?[>(–→].*)?$', a['text'])] if not ds else []
            if ds: body.append(f'<h2>HEAR THE NIGHTS IT NAMES</h2><ul class="shows">' + ''.join(map(self.night, ds[:12])) + '</ul>' + (f'<p class="src">And {len(ds) - 12} more, linked in the text below.</p>' if len(ds) > 12 else ''))
            elif len(tracks) > 2: body.append('<h2>HEAR ITS SONGS LIVE</h2><ul class="songs">' + ''.join(f'<li><a href="/song/{self.slug(n)}">{esc(n)}</a> <span class="v">{len(self.songs[n])}</span></li>' for n in tracks) + '</ul>')
        elif ds: body.append('<h2>NIGHTS IN THIS STORY</h2><ul class="shows">' + ''.join(map(self.night, ds[:8])) + '</ul>')
        if folds: body.append(('' if cut else '<h2>THE FULL STORY</h2>') + folds)
        es, n = self.essays_for([] if i == 'grateful-dead' else [t] + ([t.split()[-1]] if i in ('brent-mydland', 'vince-welnick', 'tom-constanten', 'owsley-stanley') else []) + (['Pigpen'] if i == 'ron-pigpen-mckernan' else []))
        body += [self.essay_list(es), self.chips(self.near(i)), self.credit(i, cut)]
        lead_txt = re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', lead)); desc = lead_txt[:152].rsplit(' ', 1)[0] + '…' if len(lead_txt) > 155 else lead_txt
        import html as H
        ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': f'{t} and the Grateful Dead' if i != 'grateful-dead' else 'The Grateful Dead', 'url': f'{site}/connections/{i}',
              'isBasedOn': a['url'], 'license': 'https://creativecommons.org/licenses/by-sa/4.0/', 'publisher': {'@type': 'Organization', 'name': 'NeonDeadhead', 'url': 'https://neondeadhead.com'}}
        return page(f'{t} | Dead Connections | DIAL·A·DEAD' if 'Dead' in t else f'{t} and the Grateful Dead | Dead Connections', H.unescape(desc), f'/connections/{i}', '\n'.join(x for x in body if x), ld)

    def song_story(self, n):
        """Extra blocks for /song pages: (html after the facts, html before the footer note)."""
        i = self.song_art.get(n); es, _ = self.essays_for([n] if n not in ('Drums', 'Space', 'Deal', 'Loser', 'Bertha', 'The Eleven', 'Corrina', 'Rain') else [f'{n} (Guest Post)'], 6)
        if not i: return '', self.essay_list(es)
        lead, folds, cut = self.story(i, True)
        return f'<h2>THE STORY</h2>{lead}{folds}' + self.credit(i, cut), self.essay_list(es) + self.chips(self.near(i, 10))

    def show_extra(self, d):
        """For /show pages: what else we know about this night."""
        out = self.essay_list(self.by_date.get(d, [])[:8], 'WRITTEN ABOUT THIS NIGHT')
        ids = [i for i in self.art if d in self.story_dates[i] and self.mostly(self.art[i])] if d in self._mentioned() else []
        out += self.chips(sorted(ids, key=lambda i: (self.art[i].get('kind') != 'album', self.art[i]['title']))[:10], 'THIS NIGHT CONNECTS TO')
        return out
    def _mentioned(self):
        if not hasattr(self, '_m'): self._m = {d for v in self.story_dates.values() for d in v}
        return self._m

    def year_extra(self, y):
        """For /year pages: records released, songs that turn up first, what to read."""
        rel = [i for i, a in self.art.items() if a.get('kind') == 'album' and self.mostly(a) and re.search(rf'releas\w*[^.]{{0,60}}\b{y}\b', a['text'].split('\n')[0]) and not re.search(rf'releas\w*[^.]{{0,60}}\b(?!{y})(19|20)\d\d\b', a['text'].split('\n')[0])]
        new = sorted(n for n, d in self.songs.items() if d[0][:4] == y and len(d) > 9 and y != '1965')
        es = [e for e in self.essays if e['dates'] and e['dates'][0][:4] == y]
        out = self.chips(sorted(rel, key=lambda i: self.art[i]['title']), 'RECORDS RELEASED')
        if new: out += '<h2>FIRST ON TAPE THIS YEAR</h2><ul class="songs">' + ''.join(f'<li><a href="/song/{self.slug(n)}">{esc(n)}</a></li>' for n in new) + '</ul>'
        if es: out += f'<h2>ESSAYS ABOUT {y}</h2><details><summary>{plural(len(es), "article")}</summary><ul>' + ''.join(f'<li><a href="{esc(e["url"])}">{esc(e["title"])}</a> <span class="v">— {esc(e["site"])}</span></li>' for e in sorted(es, key=lambda e: e['dates'][0])) + '</ul></details>'
        return out

    def venue_page(self, page, k, site):
        r = self.rooms[k]; ds = r['dates']; i = self.room_art.get(k); w = f'{r["name"]}, {r["city"]}' if r['city'] else r['name']
        by = defaultdict(list)
        for d in ds: by[d[:4]].append(d)
        body = [f'<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › <a href="/venues">Venues</a> › {esc(r["name"])}</div>', f'<h1>{esc(r["name"])}</h1>', f'<div class="where">{esc(r["city"])}</div>',
                f'<div class="facts"><div><b>{len(ds)}</b><span>nights on tape</span></div><div><b><a href="/show/{ds[0]}">{ds[0][:4]}</a></b><span>first on tape</span></div><div><b><a href="/show/{ds[-1]}">{ds[-1][:4]}</a></b><span>last on tape</span></div></div>']
        cut = False
        if i: lead, folds, cut = self.story(i, True); body.append(f'<h2>THE ROOM</h2>{lead}{folds}')
        from collections import Counter
        here = set(ds); top = Counter({n: len(here & s) for n, s in self.songset().items() if n not in ('Drums', 'Space')}).most_common(8)
        if len(ds) > 4: body.append('<h2>PLAYED HERE MOST</h2><ul class="songs">' + ''.join(f'<li><a href="/song/{self.slug(n)}">{esc(n)}</a> <span class="v">{c}</span></li>' for n, c in top) + '</ul>')
        body.append(f'<h2>EVERY NIGHT ({len(ds)})</h2>' + (''.join(f'<details><summary>{y} <span class="v">· {plural(len(x), "night")}</span></summary><ul>' + ''.join(f'<li><a href="/show/{d}">{long_date(d)}</a></li>' for d in x) + '</ul></details>' for y, x in sorted(by.items()))
                    if len(ds) > 12 else '<ul class="shows">' + ''.join(f'<li><a href="/show/{d}">{long_date(d)}</a></li>' for d in ds) + '</ul>'))
        short = re.sub(r' \(.*', '', r['name'])
        es, _ = self.essays_for([short] if len(short.split()) > 1 and short not in ('Fox Theatre', 'Civic Arena', 'Memorial Stadium', 'Paramount Theatre', 'Capitol Theatre', 'Stanley Theatre', 'Music Hall') else [], 8, ds)
        body.append(self.essay_list(es))
        if i: body += [self.chips(self.near(i, 8)), self.credit(i, cut)]
        body.append('<p class="src">Counted from tapes on Archive.org. The band played here more often than survives on tape in some years.</p>')
        first = f'The Grateful Dead at {w}: {plural(len(ds), "night")} on tape, {ds[0][:4]} to {ds[-1][:4]}. See every date and stream each show free.'
        ld = {'@context': 'https://schema.org', '@type': 'MusicVenue', 'name': r['name'], 'address': r['city'], 'url': f'{site}/venue/{k}', **({'sameAs': self.art[i]['url']} if i else {})}
        return page(f'Grateful Dead at {w} | DIAL·A·DEAD', first, f'/venue/{k}', '\n'.join(x for x in body if x), ld)
    def songset(self):
        if not hasattr(self, '_s'): self._s = {n: set(d) for n, d in self.songs.items()}
        return self._s

    def venues_page(self, page):
        own = [k for k in self.rooms if len(self.rooms[k]['dates']) > 1]
        def li(k, city=False):
            r = self.rooms[k]; to = f'/venue/{k}' if k in ownset else f'/show/{r["dates"][0]}'
            return f'<li><a href="{to}">{esc(r["name"])}</a> <span class="v">{esc(r["city"]) + " · " if city else ""}{len(r["dates"])}</span></li>'
        ownset = set(own); top = sorted(own, key=lambda k: -len(self.rooms[k]['dates']))[:12]
        by = defaultdict(list)
        for k, r in self.rooms.items(): by[(r['city'].rsplit(', ', 1) + ['Elsewhere'])[1] or 'Elsewhere'].append(k)
        US = dict(x.split(':') for x in 'AK:Alaska|AL:Alabama|AZ:Arizona|CA:California|CO:Colorado|CT:Connecticut|DC:Washington, D.C.|FL:Florida|GA:Georgia|HI:Hawaii|IA:Iowa|ID:Idaho|IL:Illinois|IN:Indiana|KS:Kansas|KY:Kentucky|LA:Louisiana|MA:Massachusetts|MD:Maryland|ME:Maine|MI:Michigan|MN:Minnesota|MO:Missouri|MS:Mississippi|MT:Montana|NC:North Carolina|NE:Nebraska|NH:New Hampshire|NJ:New Jersey|NM:New Mexico|NV:Nevada|NY:New York|OH:Ohio|OK:Oklahoma|OR:Oregon|PA:Pennsylvania|RI:Rhode Island|SC:South Carolina|TN:Tennessee|TX:Texas|UT:Utah|VA:Virginia|VT:Vermont|WA:Washington|WI:Wisconsin|WV:West Virginia'.split('|'))
        fix = {'NB': 'NE', 'Nb': 'NE', 'Ca': 'CA', 'California': 'CA', 'Co.': 'CO', 'Indiana': 'IN', 'Fl': 'FL', 'Oregon': 'OR', 'D.C.': 'DC', 'EN': 'England', 'GE': 'Germany', 'West Germany': 'Germany', 'SP': 'Spain', 'SW': 'Sweden', 'DE': 'Denmark', 'FR': 'France', 'Canada': 'Canada', 'ON': 'Canada', 'Ontario': 'Canada', 'BC': 'Canada', 'British Columbia': 'Canada'}
        groups = defaultdict(list)
        for st, ks in by.items():
            st = fix.get(st, st); groups[(0, US[st]) if st in US else (1, 'Denmark' if 'nmark' in st else st)] += ks
        nn = lambda ks: sum(len(self.rooms[k]['dates']) for k in ks)
        body = ('<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › Venues</div><h1>Every room they played, on tape</h1>'
                f'<p>{len(self.rooms)} places with a surviving tape. The number is nights on tape. Rooms with two or more nights have their own page.</p>'
                f'<h2>MOST NIGHTS ON TAPE</h2><ul class="shows">{"".join(li(k, True) for k in top)}</ul><h2>BY STATE AND COUNTRY</h2>'
                + ''.join(f'<details><summary>{esc(g[1])} <span class="v">· {plural(nn(ks), "night")}</span></summary><ul>' + ''.join(li(k, True) for k in sorted(ks, key=lambda k: -len(self.rooms[k]['dates']))) + '</ul></details>' for g, ks in sorted(groups.items())))
        return page(f'Every venue the Grateful Dead played, on tape | DIAL·A·DEAD', f'{len(self.rooms)} venues the Grateful Dead played from 1965 to 1995 with surviving tapes, by state and country, with every date to stream free.', '/venues', body), own

    def essays_page(self, page):
        dated, topic = defaultdict(list), defaultdict(list)
        for e in self.essays:
            if e['dates']: dated[e['dates'][0][:4]].append(e)
            else:
                y = re.findall(r'\b(19[6-9]\d)\b', e['title']); (dated[y[0]] if y and '1965' <= y[0] <= '1995' else topic[e['site']]).append(e)
        def li(e):
            d = next((x for x in e['dates'] if x in self.shows), None)
            return f'<li><a href="{esc(e["url"])}">{esc(e["title"])}</a> <span class="v">— {esc(e["site"])}</span>' + (f' · <a href="/show/{d}">hear the night</a>' if d else '') + '</li>'
        sites = defaultdict(int)
        for e in self.essays: sites[e['site']] += 1
        fold = lambda h, es: f'<details><summary>{esc(h)} <span class="v">· {plural(len(es), "article")}</span></summary><ul>{"".join(map(li, es))}</ul></details>'
        body = ('<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › Essays</div><h1>The deep reading list</h1>'
                f'<p>{len(self.essays):,} articles by the fans and researchers who dug this history up. We list the titles and link you to their sites. The writing is theirs.</p>'
                f'<ul class="shows">' + ''.join(f'<li>{esc(s)} <span class="v">— {plural(n, "article")}</span></li>' for s, n in sorted(sites.items(), key=lambda x: -x[1])) + '</ul>'
                '<h2>BY YEAR</h2>' + ''.join(fold(y, sorted(es, key=lambda e: e['dates'][:1] or ['9'])) for y, es in sorted(dated.items())) + '<h2>BY SITE, NO SINGLE YEAR</h2>' + ''.join(fold(s, sorted(es, key=lambda e: e['title'].lower())) for s, es in sorted(topic.items())))
        return page(f'{len(self.essays):,} Grateful Dead essays, by year | Dead Connections', f'{len(self.essays):,} articles on Grateful Dead shows, songs, venues and people from independent researchers, sorted by year, each linked to the original.', '/connections/essays', body)

    def home_page(self, page):
        groups = defaultdict(list)
        for i in self.topics: groups[self.shelf(i)].append(i)
        key = lambda i: re.sub(r'^(the|a) |[^a-z0-9 ]', '', self.art[i]['title'].lower())
        n_song, n_room = len(self.song_art), sum(len(r['dates']) > 1 for r in self.rooms.values())
        body = ['<div class="crumbs"><a href="/">Home</a> › Connections</div><h1>Dead Connections</h1>',
                f'<p>Band history, AI connectors and data products. See how the people, songs, rooms and records tie together. Any date we have a tape for is a link you can play.</p>',
                hotline.card(),
                '<input id="q" type="search" placeholder="Find a person, song, room or record" aria-label="Search Dead Connections" autocomplete="off"><ul class="shows" id="r" hidden></ul>',
                f'<div class="tiles"><a href="#history"><b>Band History</b><span>Thirty years, seven eras</span></a><a href="/agents"><b>AI Connectors</b><span>Connect your AI, free</span></a><a href="/hey"><b>Hey, AI</b><span>Letters to AI models</span></a><a href="/data"><b>Data Products</b><span>Counts, gaps, downloads</span></a><a href="/shows"><b>Shows</b><span>Every night, with setlists</span></a><a href="/songs"><b>Songs</b><span>{len(self.songs)} songs, {n_song} with their story</span></a><a href="/venues"><b>Venues</b><span>{len(self.rooms)} rooms, every night</span></a>'
                f'<a href="/connections/essays"><b>Essays</b><span>{len(self.essays):,} articles to read</span></a><a href="/embed"><b>Add the Player</b><span>To your site or your agent</span></a></div>',
                self.chips([i for i in START if i in self.art], 'START HERE'), '<h2 id="history">BAND HISTORY</h2>']
        for yrs, name, a, b, text, ids in ERAS:
            n = sum(a <= d <= b for d in self.shows); ys = sorted({d[:4] for d in self.shows if a <= d <= b})
            body.append(f'<details><summary>{yrs} · <b>{esc(name)}</b> <span class="v">· {plural(n, "night")}</span></summary><div class="in"><p>{esc(text)}</p><div class="years">'
                        + ''.join(f'<a href="{self.path[i]}">{esc(bare(self.art[i]["title"]))}</a>' for i in ids if i in self.art) + '</div><p>Every show: ' + ' · '.join(f'<a href="/year/{y}">{y}</a>' for y in ys) + '</p></div></details>')
        body.append('<h2>THE SHELVES</h2>')
        for k, label, about in SHELVES:
            ids = sorted(groups.get(k, []), key=key)
            if ids: body.append(f'<details id="{k}"><summary><b>{label}</b> <span class="v">· {len(ids)}</span></summary><div class="in"><p>{esc(about)}.</p><ul class="cols">' + ''.join(f'<li><a href="{self.path[i]}">{esc(bare(self.art[i]["title"]))}</a></li>' for i in ids) + '</ul></div></details>')
        body.append('<p class="src">The hotline and Cornell ’77 stories are ours. The others come from Wikipedia under <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>, credited on each page. Counts are our own, from tapes on Archive.org. '
                    'Also worth your time: <a href="https://artsites.ucsc.edu/GDead/agdl/">The Annotated Grateful Dead Lyrics</a>, <a href="https://www.deaddisc.com/">the Family Discography</a>, <a href="https://www.gdao.org/">Grateful Dead Archive Online</a> and <a href="https://www.dead.net/">Dead.net</a>. '
                    'Your AI can search all of this too: <a href="/agents">connect it</a>, or see every <a href="/agentic-resources">Grateful Dead agentic resource</a> we know of. Curious what else is out there? See <a href="/grateful-dead-ai">AI Grateful Dead tools</a>, ours and other people\'s. For a show from today\'s date every day, follow <a href="/feed.xml">This Day in Dead History</a>.</p>')
        body.append('''<script>
(()=>{const q=document.getElementById('q'),r=document.getElementById('r');let D;
const k=s=>s.toLowerCase().replace(/['’.]/g,'').replace(/[^a-z0-9]+/g,' ').trim();
const load=()=>D||=fetch('/connections/find.json').then(x=>x.json()).then(a=>a.map(x=>[...x,k(x[0])])).catch(()=>{D=null;return []});
q.onfocus=load;q.oninput=async()=>{const v=k(q.value);if(!v){r.hidden=true;return;}const a=await load();if(k(q.value)!==v)return;
const w=v.split(' '),h=a.filter(x=>w.every(y=>x[3].includes(y))).sort((x,y)=>(y[3].startsWith(v)-x[3].startsWith(v))||x[3].length-y[3].length).slice(0,12);
r.replaceChildren(...h.map(x=>{const l=document.createElement('li'),e=document.createElement('a'),s=document.createElement('span');e.href=x[1];e.textContent=x[0];s.className='v';s.textContent=' — '+x[2];l.append(e,s);return l;}));
if(!h.length){const l=document.createElement('li');l.textContent='Nothing by that name. Try a shorter word.';r.append(l);}r.hidden=false;};
const o=()=>{const d=location.hash.length>1&&document.getElementById(location.hash.slice(1));if(d&&d.tagName==='DETAILS'){d.open=true;d.scrollIntoView();}};o();addEventListener('hashchange',o);})();
</script>''')
        return page('Dead Connections: Grateful Dead band history, AI connectors and data products | DIAL·A·DEAD', f'A Grateful Dead reference wired to the music: {len(self.topics)} topics, {len(self.songs)} songs, {len(self.rooms)} venues and {len(self.essays):,} essays, with every show linked to a free stream.', '/connections', '\n'.join(body))

    # ── The same facts as JSON, for the MCP dead_connections tool and /api/connections ──
    def node(self, path, title, kind, i=None, nights=(), basis='', songs=(), essays=()):
        """What one thing connects to. Written beside its page: /connections/jerry-garcia.json."""
        a = self.art.get(i); n = {'title': title, 'kind': kind, 'page': path}
        if a:
            first = next((p for p in a['text'].split('\n') if p.strip() and p[:2] != '=='), '')
            n['about'] = first if len(first) < 700 else first[:700].rsplit(' ', 1)[0] + '…'
            n['source'] = {'title': a['title'], 'site': a['source'], 'url': a['url'], 'license': a['license']}
        n['nights'], n['nights_are'] = list(nights), basis
        if a and basis != 'named in its story': n['story_nights'] = self.story_dates[i]
        n['related'] = [[bare(self.art[t]['title']), self.path[t], self.label(t)] for t in (self.near(i, 14) if a else [])]
        n['songs'] = [[s, f'/song/{self.slug(s)}'] for s in songs]
        n['essays'] = [{k: e[k] for k in ('title', 'url', 'site')} for e in essays]
        with open(path[1:] + '.json', 'w', encoding='utf-8') as f: json.dump(n, f, ensure_ascii=False, separators=(',', ':'))

    def label(self, i):
        p = self.path[i]
        return 'song' if p.startswith('/song/') else 'venue' if p.startswith('/venue/') else LABEL[self.shelf(i)]

    def write_data(self, own):
        for i in self.topics:
            t = bare(self.art[i]['title']); ds, basis = self.story_dates[i], 'named in its story'
            if TENURE.get(i): ds, basis = [d for d in sorted(self.shows) if any(x <= d <= y for x, y in TENURE[i])], 'on tape while in the band'
            self.node(self.path[i], t, self.label(i), i, ds, basis, essays=[] if i == 'grateful-dead' else self.essays_for([t], 8)[0])
        for n, ds in self.songs.items(): self.node(f'/song/{self.slug(n)}', n, 'song', self.song_art.get(n), ds, 'on tape', essays=self.essays_for([n], 6)[0] if len(n.split()) > 1 else [])
        for k in own:
            r = self.rooms[k]; here = set(r['dates'])
            top = sorted((n for n in self.songs if n not in ('Drums', 'Space')), key=lambda n: (-len(here & self.songset()[n]), n))[:8]
            self.node(f'/venue/{k}', f'{r["name"]}, {r["city"]}', 'venue', self.room_art.get(k), r['dates'], 'on tape there', top, self.essays_for([], 8, r['dates'])[0])
        # night -> [venue page, topic pages that name it]
        at = {d: [i for i in self.art if d in self.story_dates[i] and self.mostly(self.art[i])] for d in self._mentioned()}
        nights = {d: [f'/venue/{self.room_of[d]}' if self.room_of.get(d) in own else '', sorted(self.path[i] for i in at.get(d, []))] for d in sorted(self.shows)}
        with open('connections/nights.json', 'w') as f: json.dump(nights, f, ensure_ascii=False, separators=(',', ':'))

    def find(self):
        rows = [[bare(self.art[i]['title']), self.path[i], self.label(i)] for i in self.topics] + [[n, f'/song/{self.slug(n)}', 'song'] for n in self.songs]
        rows += [[f'{r["name"]}, {r["city"]}', f'/venue/{k}' if len(r['dates']) > 1 else f'/show/{r["dates"][0]}', 'venue'] for k, r in self.rooms.items()]
        return rows
