"""
setlist_pages.py — the setlist on a show page, pages for nights nobody taped, and /shows. Used by build_pages.py;
the data is setlists/YYYY.json from build_setlists.py.

/shows answers "every Grateful Dead show, setlists, free API, for my AI agent" on one page, in plain sentences.
AI search quotes a page that says the whole thing itself, so keep the claims, the address and the curl lines there.
"""
import json
from collections import Counter, defaultdict
import build_pages as P
from build_pages import SITE, esc, long_date, real, slug

CREDIT = '<a href="https://github.com/jefmsmit/gdshowsdb">gdshowsdb</a> by Jeff Smith and contributors (<a href="/setlists/LICENSE.txt">MIT license</a>)'
UNKNOWN = 'Unidentified song'

def load():
    out = {}
    for y in range(1965, 1996):
        with open(f'setlists/{y}.json', encoding='utf-8') as f: out.update(json.load(f))
    return out

def listed(v): return [x for x in v if x['sets']]
def bare(s): return s.removesuffix(' >')
def songs(sets): return list(dict.fromkeys(bare(s) for x in sets for t in x['sets'] for s in t['songs'] if bare(s) != UNKNOWN))
def line(sets, n=4): f = songs(sets); return ', '.join(f[:n]) + (' and more' if len(f) > n else '')
def ld_songs(sets): return [{'@type': 'MusicComposition', 'name': s} for s in songs(sets)]
def place(x): return ', '.join(p for p in (real(x['venue']), real(x['city'])) if p)
def song_link(n, known): return f'<a href="/song/{slug(n)}">{esc(n)}</a>' if n in known else esc(n)

def section(sets, known, tape=()):
    """The night in order, set by set. A song links to its page when it has one."""
    h = '<h2>SETLIST</h2>'
    for i, x in enumerate(sets, 1):
        for t in x['sets']:
            name = (f'Show {i}, ' if len(sets) > 1 else '') + t['name']
            if name != 'Setlist': h += f'<h3>{esc(name)}</h3>'
            h += '<ul class="shows set">' + ''.join(
                f'<li>{song_link(bare(s), known)}' + (' <span class="v">&gt;</span>' if s != bare(s) else '') + '</li>' for s in t['songs']) + '</ul>'
    more = [x for x in tape if x not in songs(sets)]
    seg = any(s != bare(s) for x in sets for t in x['sets'] for s in t['songs'])
    return h + '<p class="src">' + (f'Also labeled on our tape: {", ".join(song_link(x, known) for x in more)}. ' if more else '') + (
        'A &gt; means it ran into the next song. ' if seg else '') + f'Setlist from {CREDIT}.</p>'

def follows(sets):
    """For each song, what came right after it in the same set, and how often."""
    out = defaultdict(Counter)
    for v in sets.values():
        for x in listed(v):
            for t in x['sets']:
                s = [bare(y) for y in t['songs']]
                for a, b in zip(s, s[1:]):
                    if a != b and UNKNOWN not in (a, b): out[a][b] += 1
    return out

def after(n, table, known):
    """Song page: the songs that most often came next. Needs a pattern, so ten or more, and three or more of a kind."""
    c = table.get(n) or Counter(); total = c.total(); top = [(b, k) for b, k in c.most_common(5) if k > 2]
    if total < 10 or not top: return ''
    return (f'<h2>WHAT CAME NEXT</h2><p>The songs that most often followed {esc(n)} in the same set, out of {total:,} times in the setlists we have.</p><ul class="songs">'
            + ''.join(f'<li>{song_link(b, known)} <span class="v">{k}</span></li>' for b, k in top) + f'</ul><p class="src">From {CREDIT}.</p>')

def nav(prev, nxt):
    return ('<div class="nav">' + (f'<a href="/show/{prev}">← {esc(long_date(prev))}</a>' if prev else '<span></span>')
            + (f'<a href="/show/{nxt}">{esc(long_date(nxt))} →</a>' if nxt else '<span></span>') + '</div>')

def untaped(k, sets, prev, nxt, near, known):
    """A night with a setlist and no recording: say so plainly, and offer the nearest night that has one."""
    d, y, w = long_date(k), k[:4], place(sets[0])
    title = P.show_title(k, w, sets)
    desc = f'What the Grateful Dead played on {d}' + (f' at {w}' if w else '') + f': {line(sets)}. We have the setlist, but no recording to play.'
    body = (f'<div class="crumbs"><a href="/">Home</a> › <a href="/shows">Shows</a> › <a href="/year/{y}">{y}</a> › {esc(d)}</div>' + P.show_h1(k)
            + (f'<div class="where">{esc(w)}</div>' if w else '') + '<div class="meta">Setlist only · we have no recording of this night</div>' + __import__('build_orbs').html(k, P.num_date(k))
            + section(sets, known) + ('<p>Setlists from the early years are often partial.</p>' if y < '1971' else '')
            + f'<h2>HEAR THE NEAREST NIGHT ON TAPE</h2><a class="play" href="/?date={near}">▶ PLAY {esc(long_date(near).upper())}</a>' + nav(prev, nxt))
    ld = {'@context': 'https://schema.org', '@type': 'MusicEvent', 'name': f'Grateful Dead — {d}', 'alternateName': f'Grateful Dead {P.num_date(k)}', 'startDate': k, 'endDate': k, 'description': desc,
          'performer': {'@type': 'MusicGroup', 'name': 'Grateful Dead'}, 'workPerformed': ld_songs(sets), 'url': f'{SITE}/show/{k}',
          'location': {'@type': 'Place', 'name': real(sets[0]['venue']) or 'Unknown venue', 'address': real(sets[0]['city']) or 'Unknown'}}
    return P.page(title, desc, f'/show/{k}', body, ld)

def year_extra(lost, y):
    if not lost: return ''
    li = lambda k, v: ('<li>' + (f'<a href="/show/{k}">{esc(long_date(k))}</a>' if listed(v) else esc(long_date(k)))
                       + (f' <span class="v">— {esc(place(v[0]))}</span>' if place(v[0]) else '') + '</li>')
    return (f'<h2>NO RECORDING ({len(lost)})</h2><p>More {y} nights from {CREDIT}. We have no recording of these. A linked date has a setlist.</p>'
            f'<ul class="shows">{"".join(li(k, v) for k, v in lost)}</ul>')

FAMOUS = [('1977-05-08', 'Barton Hall, Cornell'), ('1972-08-27', 'Veneta, Oregon'), ('1970-02-13', 'Fillmore East'),
          ('1978-09-16', 'Giza, Egypt'), ('1995-07-09', 'Soldier Field, the last one')]

def shows_page(by_year, sets, lost, shows):
    tape, n = len(shows), sum(bool(listed(v)) for v in sets.values()); total = len(set(shows) | set(sets))
    title = 'Every Grateful Dead show: setlists, music and a free API for AI agents'
    desc = (f'{total:,} Grateful Dead nights, 1965 to 1995: {tape:,} to play free, and setlists in order for {n:,}. '
            'The same data is a free JSON API and MCP server for AI agents. No key.')
    yrs = ''.join(f'<li><a href="/year/{y}">{y}</a> <span class="v">{len(ks)} to play' + (f', {len(lost[y])} more' if lost.get(y) else '') + '</span></li>'
                  for y, ks in sorted(by_year.items()))
    get = lambda label, cmd: f'<p>{label}:</p><pre>{esc(cmd)}</pre>'
    body = ('<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › Shows</div><h1>Every Grateful Dead show</h1>'
            f'<p>The Grateful Dead’s nights from 1965 to 1995, {total:,} of them. You can play {tape:,} here, free, and read setlists in the order played for {n:,}. '
            'AI agents get the same thing, music included, through a free MCP server and JSON API with no key.</p>'
            f'<div class="facts"><div><b>{total:,}</b><span>nights</span></div><div><b>{tape:,}</b><span>with music to play</span></div><div><b>{n:,}</b><span>with a setlist</span></div></div>'
            f'<h2>PICK A YEAR</h2><ul class="songs">{yrs}</ul><p class="src">“More” means nights we know of but have no recording for.</p>'
            '<h2>A FEW TO START WITH</h2><ul class="shows">' + ''.join(f'<li><a href="/show/{k}">{long_date(k)}</a> <span class="v">— {esc(x)}</span></li>' for k, x in FAMOUS) + '</ul>'
            '<h2>FOR YOUR AI AGENT</h2><p>Connect this MCP server and your agent can find a show, read its setlist and play it. It works with Claude, ChatGPT, Gemini, Cursor and other AI apps. <a href="/agents">How to connect</a></p>'
            '<div class="addr"><code>https://dialadead.com/mcp</code></div>' + get('In Claude Code', 'claude mcp add --transport http dial-a-dead https://dialadead.com/mcp')
            + '<h2>GRATEFUL DEAD API</h2><p>Free JSON over plain web requests. No key, no sign-up.</p>'
            + get('One night, with its setlist and a stream link for each track', 'curl "https://dialadead.com/api/setlist?date=1977-05-08"')
            + get('A year of setlists in one file', 'curl https://dialadead.com/setlists/1977.json')
            + get('Shows by place, tour or era', 'curl "https://dialadead.com/api/shows?q=Europe%2072"')
            + get('Every night of a song', 'curl "https://dialadead.com/api/song?name=Dark%20Star"')
            + '<p>All of it is described in <a href="/openapi.json">OpenAPI</a>, and there are <a href="/data">CSV files</a> too.</p>'
            f'<h2>WHERE IT COMES FROM</h2><p>The music streams from <a href="https://archive.org/details/GratefulDead">Archive.org</a>. Setlists are from {CREDIT}. '
            'Early nights may be missing or partial, and some dates are rehearsals or studio sessions. Where a setlist and our tape plainly disagree, we show what’s on the tape. Fan-made, not affiliated with the band.</p>')
    url = SITE + '/shows'
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Dataset', 'name': 'Grateful Dead shows and setlists, 1965 to 1995', 'description': desc, 'url': url, 'isAccessibleForFree': True,
         'keywords': ['Grateful Dead', 'setlists', 'concerts', 'free API', 'MCP server', 'AI agents'], 'temporalCoverage': '1965-05-05/1995-07-09',
         'variableMeasured': ['date', 'venue', 'city', 'setlist'], 'isBasedOn': 'https://github.com/jefmsmit/gdshowsdb', 'license': 'https://opensource.org/license/mit',
         'creator': {'@type': 'Organization', 'name': 'NeonDeadhead', 'url': 'https://neondeadhead.com'},
         'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': f'{SITE}/setlists/{y}.json'} for y in range(1965, 1996)]},
        {'@type': 'WebAPI', 'name': 'Dial-A-Dead: Grateful Dead API and MCP server', 'description': 'Find Grateful Dead shows, read setlists and get stream links. Free, no key.',
         'url': url, 'documentation': SITE + '/openapi.json', 'provider': {'@type': 'Organization', 'name': 'NeonDeadhead', 'url': 'https://neondeadhead.com'}},
        {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Connections', 'item': SITE + '/connections'},
                                                        {'@type': 'ListItem', 'position': 2, 'name': 'Shows', 'item': url}]}]}
    return P.page(title, desc, '/shows', body, ld)
