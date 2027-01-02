"""shape_pages.py: draws each /shape/ page (/shape/morning-dew) from its JSON (see build_shape.py). Run by build_pages.py."""
import json, statistics
from urllib.parse import quote_plus

GLYPH = '<style>.doc pre.glyph{white-space:pre;font-size:clamp(5px,1.65vw,12px);letter-spacing:0;line-height:1.3}.letters{margin-top:16px}.letters details{margin:0 0 10px}.doc pre.glyph{margin-top:10px}</style>\n'
STYLE = '''<style>
.wave{display:block;width:100%;fill:var(--a)}#big .wave{height:150px}.now{background:var(--well);box-shadow:var(--well-sh);border-radius:22px;padding:16px 18px;scroll-margin-top:12px}
.now h3{margin:0;font-size:18px}.doc .now p{margin:6px 0 0}.now .ax{margin:4px 0 8px}.now .play{margin:14px 0 2px}.now ul{margin:10px 0 0}.now b{color:var(--ink)}
.era{display:grid;grid-template-columns:1fr 1fr;gap:12px}.era div{background:var(--key);box-shadow:var(--key-sh);border-radius:16px;padding:12px 14px}.era .wave{height:58px;fill:var(--b)}.era b{display:block;color:var(--ink);line-height:1.35}.era span{font-size:13px;color:var(--dim)}
.sort{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}.sort button{background:var(--key);color:var(--ink);box-shadow:var(--key-sh);font-size:13px;padding:9px 14px;border-radius:14px}.sort button[aria-pressed=true]{background:var(--gloss),var(--a);color:var(--on)}
.doc .rows{list-style:none;padding:8px 12px;background:var(--well);box-shadow:var(--well-sh);border-radius:18px}.doc .rows li{margin:0;display:flex;align-items:end;border-bottom:1px solid var(--line)}.doc .rows a{display:grid;grid-template-columns:78px 1fr 44px;gap:10px;align-items:end;padding:5px 2px;text-decoration:none;color:var(--txt);font-size:13px;flex:1;min-width:0}.doc .rows .pl{display:block;flex:0 0 38px;padding:9px 0 7px;text-align:right;color:var(--a);font-size:15px;line-height:1}.favs .pl{padding:6px 8px;color:var(--a)}html.read .pl{color:#ff6db5!important}
.rows .wave{height:26px;fill:var(--c)}.rows a:hover .wave,.rows a[aria-current] .wave{fill:var(--a)}.rows a[aria-current]{color:var(--ink);font-weight:700}.rows em{font-style:normal;text-align:right;color:var(--dim)}
.doc pre.glyph{white-space:pre;font-size:clamp(5px,1.65vw,12px);letter-spacing:0;line-height:1.3}html.read .rows .wave,html.read .wave{fill:var(--c)}@media(max-width:480px){.era{grid-template-columns:1fr}}
.big{position:relative;cursor:pointer;touch-action:pan-y}.big svg+svg{position:absolute;inset:0;clip-path:inset(0 calc(100% - var(--p,0%)) 0 0)}#big .big svg:first-child{opacity:.4}.big i{position:absolute;top:0;bottom:0;left:var(--p,0%);width:2px;background:var(--ink)}
.acts{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:12px}.acts [hidden]{display:none}.acts button{padding:10px 16px;font-size:14px}.acts .alt{background:var(--key);color:var(--ink);box-shadow:var(--key-sh)}.doc .now #live{min-height:1.6em;color:var(--c);font-weight:700}
.dots{position:relative;height:220px;margin:6px 0 0 30px;border-bottom:1px solid var(--line);cursor:pointer}.dots svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}.dots path{fill:none;stroke:var(--a);stroke-width:3;vector-effect:non-scaling-stroke;stroke-linejoin:round}
.dots i{position:absolute;width:8px;height:8px;margin:-4px;border-radius:50%;background:var(--c);opacity:.75}.dots i.on{background:var(--ink);opacity:1;width:14px;height:14px;margin:-7px}.dots u{position:absolute;left:-30px;right:0;border-top:1px solid var(--line);font-size:12px;line-height:1;color:var(--dim);text-decoration:none;padding-top:3px}
.axis{margin-left:30px}.doc .axis+p{margin-top:8px}.say{margin:0 0 14px}.say b{color:var(--ink)}
</style>
'''
def dots(i, pts, mids, lo, hi, ticks, y0, say, tick=str):
    """A dot for each night and a line through the middle of each year. Tapping reads a dot out: data-t holds its words."""
    from datetime import date as D
    span = (D(1996, 1, 1) - D(y0, 1, 1)).days; X = lambda k: (D.fromisoformat(k) - D(y0, 1, 1)).days / span * 100; Y = lambda b: (hi - b) / (hi - lo) * 100; line, was = '', 0
    for y, m in mids.items(): line += f"{'L' if int(y) - was == 1 else 'M'}{X(y + '-07-01'):.1f} {Y(m):.1f}"; was = int(y)
    return (f'<div class="dots" id="{i}" role="img" aria-label="One dot for each night, {y0} to 1995.">' + ''.join(f'<u style="top:{Y(b):.1f}%">{tick(b)}</u>' for b in ticks)
            + f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="{line}"/></svg>' + ''.join(f'<i data-d="{k}" data-t="{say(b)}" style="left:{X(k):.1f}%;top:{Y(b):.1f}%"></i>' for k, b in pts) + '</div>'
            '<div class="ax axis">' + ''.join(f'<span>{round(y0 + n * (1995 - y0) / 4)}</span>' for n in range(5)) + '</div>')

# ── What each song's shape shows: one function per song, because no two songs have the same story ──
def dew_finds(c):
    V, M, clock, esc, say, long_date = c.V, c.M, c.clock, c.esc, c.say, c.long_date
    valley = [v for v in V if M(v)['quietest_level'] < 50]; late = [v for v in V if v['date'] >= '1968']; dips = [v for v in late if M(v)['quietest_level'] < 50]
    spot = statistics.median(M(v)['quietest_at'] / M(v)['seconds'] for v in dips)
    first = [v for v in V if v['date'] < '1968']; flat = sum(M(v)['quietest_level'] >= 50 for v in first)
    climb = max(valley, key=lambda v: M(v)['climb_seconds'])
    return (f'<li><b>It has a valley.</b> Since 1968, {len(dips)} of {len(late)} versions drop below half their peak level in the middle, usually about {spot * 100:.0f}% of the way through. Then comes the climb.</li>'
        f'<li><b>The valley wasn’t there at first.</b> In 1967, {flat} of {len(first)} versions never drop that far. They also run about {clock(round(statistics.median(M(v)["seconds"] for v in first)))}, against {clock(round(statistics.median(M(v)["seconds"] for v in late)))} later.</li>'
        f'<li><b>The longest climb</b> we measured is on {say(climb["date"], esc(long_date(climb["date"])))}: about {clock(M(climb)["climb_seconds"])} from the quietest point to near full volume.</li>')

def eyes_finds(c):
    V, M, clock = c.V, c.M, c.clock; up = sum(M(v)['quietest_level'] >= 50 for v in V); md = lambda *y: clock(round(statistics.median(M(v)['seconds'] for v in V if v['date'][:4] in y)))
    lo, hi = min(V, key=lambda v: M(v)['seconds']), max(V, key=lambda v: M(v)['seconds']); link = lambda v: c.say(v['date'], c.esc(c.long_date(v['date'])))
    est = [v for v in V if v['documented'].get('before') == 'Estimated Prophet']
    return (f'<li><b>It stays up.</b> {up} of {len(V)} versions never drop below half their peak level in the middle. It climbs for the first minute or two, then rolls along. <a href="/shape/morning-dew">Morning Dew</a> does the opposite: nearly every version has a deep valley.</li>'
        f'<li><b>It shrank by half, then grew back.</b> The usual version ran {md("1974")} in 1974, {md("1987")} in 1987 and {md("1994")} in 1994.</li>'
        f'<li><b>Shortest and longest:</b> {M(lo)["length"]} on {link(lo)}, and {M(hi)["length"]} on {link(hi)}.</li>'
        f'<li><b>It had a partner.</b> On {len(est)} of these nights it came right after Estimated Prophet, mostly from 1977 to 1989. Jerry said the two songs share the same notes, starting from different places.</li>'
        '<li><b>The lost ending.</b> In 1973 and 1974 many versions finished with a tricky section in seven beats. It was dropped after October 20, 1974. <a href="/?mix=1973-08-01:Eyes+of+the+World&amp;t=980">Hear it start on August 1, 1973</a>, at 16:24.</li>')
def eyes_long(c):
    from build_shape import clock; y = {}; pts = [(v['date'], c.M(v)['seconds']) for v in c.V]
    for d, s in pts: y.setdefault(d[:4], []).append(s)
    return ['<h2 id="length">How long</h2><p>Each dot is a night, and the line is the middle of each year. Tap a dot.</p>' + c.dots('longs', pts, {k: statistics.median(v) for k, v in y.items()}, 240, 1560, (1500, 900, 300), 1973, clock, lambda b: f'{b // 60}m')
            + '<p id="dot2" role="status">The long, open jams of 1973 and 1974 shrank through the ’80s and came back in the ’90s.</p>']

# What the lyrics are about, in our words. Never the lyrics themselves: they are under copyright.
SONGS = {'Morning Dew': {'theme': 'Bonnie Dobson wrote it in Los Angeles after an evening of talk about nuclear war, with the film “On the Beach” in mind. Two people, the last ones left, talk about what they can and can’t hear outside. The Dead recorded it in January 1967, for their first album.',
                         'start': '1977-05-08', 'key': 'D Mixolydian', 'card': 'Every version drawn by how loud it gets: the valley, the climb and how they changed.',
    'desc': 'See the valley, the climb and how the song changed.', 'bpm': (40, 100, (90, 70, 50)), 'finds': dew_finds, 'limits': '<li>The earliest tape here is labeled January 14, 1967. Some researchers doubt the song was played that day.</li>',
    'pace': 'It was quick in 1967, going by the one tape we could time. It slowed until the early ’70s, then slowly picked up again.',
    'paces': lambda c: f'1969: about {c.mid("1969")} beats a minute. 1972 to 1974: about {c.mid("1972", "1973", "1974")}. 1993 to 1995: about {c.mid("1993", "1994", "1995")}.',
    'check': lambda c: f'Archive.org made most of them with a program called Essentia, which often counts this song double. So we timed how long the chords take to come round again on {len(c.T["checked"])} fan-made tapes. It is 16 beats every time, from 1967 to 1994, which shows what the real count is.',
    # What other sites say, read by hand on the day given. Link to them and use our own words. 'match' is whether our measurements agree.
    'elsewhere': [
        {'site': 'Ethan Hein, music teacher', 'about': 'harmony', 'url': 'https://www.ethanhein.com/wp/2021/morning-dew/', 'match': True,
         'says': 'The song is in D Mixolydian and turns toward D minor at the F chord, nine bars into each verse. His favorite part of Cornell ’77 is about eight minutes in, when the band goes quiet. We measured the quietest point at 7:23.'},
        {'site': 'Grateful Dead Guide, essay by Stev Lenon', 'about': 'history', 'url': 'https://deadessays.blogspot.com/2017/03/morning-dew-guest-post.html', 'match': True,
         'says': 'The first album took it too fast, it began to slow by late 1968, and the early ’70s made it stately. Our tempo readings show the same slowdown.'},
        {'site': 'Kyoto University, ISMIR 2022', 'about': 'tempo', 'url': 'https://doi.org/10.5281/zenodo.7342596', 'match': True,
         'says': 'Researchers measured 15 other Dead songs and found they sped up by more than 10% in the 1980s. Morning Dew got quicker in the early ’80s too.'},
        {'site': 'SongBPM', 'about': 'tempo', 'url': 'https://songbpm.com/@grateful-dead/morning-dew', 'match': None,
         'says': 'Lists the 1967 studio version at 93 beats a minute, close to the 94 we found on a tape from that year. It gives the key as G, which Hein’s reading doesn’t support.'},
        {'site': 'Music I Want', 'about': 'tempo', 'url': 'https://musiciwant.com/song/morning-dew-grateful-dead', 'match': False,
         'says': 'Lists the studio version at 70 and calls it an estimate. It doesn’t fit what we hear on the 1967 tape.'}],
    'fans': {'site': 'headyversion', 'url': 'https://headyversion.com/song/184/grateful-dead/morning-dew/', 'read': '2027-01-01',
             'top': [['1977-05-08', 254], ['1972-05-26', 215], ['1987-09-18', 196], ['1974-10-18', 162], ['1977-05-22', 160]]}, 'words': ('The Annotated Grateful Dead Lyrics', 'https://artsites.ucsc.edu/GDead/agdl/')},
 'Eyes of the World': {'theme': 'Robert Hunter said it is a song about compassion: being able to see things from someone else’s point of view. Jerry Garcia kept the words on his desk for years before he found music for them, and said he wanted the feel of a samba. They first played it on February 9, 1973, and it came out that year on “Wake of the Flood.”',
    'start': '1974-08-06', 'key': 'E major', 'card': 'Every version drawn by how loud it gets, and how it sped up, shrank and stretched out again.',
    'after': '<a class="feature" href="/remembers"><small>NEW · THE OTHER WAY AROUND</small><b>The song remembers</b><span>Its whole life with the band, told by the song, with a liquid orb for every night.</span></a>', 'desc': 'See how it sped up, shrank and stretched out again.', 'bpm': (90, 150, (140, 120, 100)), 'finds': eyes_finds, 'more': eyes_long,
    'limits': '<li>Two nights are left out because the tape splits the song into pieces: August 4, 1973 and August 13, 1975.</li>',
    'pace': 'It settled near 108 in 1973 and 1974, and came back from the 1975 break faster. In the mid-’80s it was anyone’s guess: in 1985 one night ran at 101 and another at 144. Then, between March 19 and March 25, 1990, it dropped from about 128 to 101 and mostly stayed there.', 'paces': lambda c: f'1973 and 1974: about {c.mid("1973", "1974")} beats a minute. 1986 to 1989: about {c.mid("1986", "1987", "1988", "1989")}. 1991 to 1995: about {c.mid("1991", "1992", "1993", "1994", "1995")}.',
    'check': lambda c: f'Archive.org made most of them with a program called Essentia. Some years bunch near 105 and 140, which can be a sign of miscounting, so we checked. We took the chords of one night, March 25, 1990, and sped them up or slowed them down until they lined up with {len(c.T["checked"]) - 1} other fan-made tapes. The speeds matched to within a few beats every time. We left out the few readings below 97 or above 150, because no tape we checked goes there.',
    'elsewhere': [
        {'site': 'Eyes of the World: A Field Guide, by Kell C. Mercer', 'about': 'history and tempo', 'url': 'https://deadessays.blogspot.com/2013/12/eyes-of-world-field-guide-guest-post.html', 'match': True, 'says': 'A fan’s deep study. It says the song sped up from June 1976 and slowed down again on March 25, 1990. Our readings land on the same two dates. One difference: it describes the whole stretch as fast, and we find 1987 and 1988 slower than the years around them. It also tells the story of the lost ending.'},
        {'site': 'Ethan Hein, music teacher', 'about': 'harmony', 'url': 'https://www.ethanhein.com/wp/2024/what-does-jerry-garcia-play-on-eyes-of-the-world-and-why-does-it-sound-so-cool/', 'match': None,
         'says': 'He charts Jerry’s opening solo from November 11, 1973. The groove sits on one chord, E major seventh, which sounds settled and unsettled at the same time. He calls that the heart of the song.'},
        {'site': 'Kyoto University, ISMIR 2022', 'about': 'tempo', 'url': 'https://doi.org/10.5281/zenodo.7342596', 'match': True,
         'says': 'Eyes of the World is one of the 15 Dead songs they measured. Together the 15 sped up by more than 10% in the 1980s. Our readings for this song are quicker in the early and middle ’80s than in the ’70s.'},
        {'site': 'SongBPM', 'about': 'tempo', 'url': 'https://songbpm.com/@grateful-dead/eyes-of-the-world', 'match': True,
         'says': 'Lists the 1973 studio version at 107 beats a minute, right beside our live readings from that year. It gives the key as A, where Hein hears E.'}],
    'fans': {'site': 'headyversion', 'url': 'https://headyversion.com/song/90/grateful-dead/eyes-of-the-world/', 'read': '2027-01-01',
             'top': [['1974-08-06', 447], ['1990-03-29', 427], ['1977-09-03', 276], ['1974-10-19', 236], ['1974-06-18', 216]]}, 'words': ('The Annotated Grateful Dead Lyrics', 'https://artsites.ucsc.edu/GDead/agdl/')}}
num = lambda k: f'{int(k[5:7])}/{int(k[8:])}/{k[2:4]}'

def path(v):
    """One filled outline, 100 high and one unit per level."""
    return 'M0 100' + ''.join(f'L{i} {100 - x}' for i, x in enumerate(v)) + f'L{len(v) - 1} 100Z'
half = lambda v: [(a + b) // 2 for a, b in zip(v[::2], v[1::2])]     # the small pictures don't need every point
def svg(v, width='', label=''):
    return f'<svg class="wave" viewBox="0 0 {len(v) - 1} 100" preserveAspectRatio="none"{width} ' + (f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"') + f'><path d="{path(v)}"/></svg>'

def html(song, page, SITE, esc, slug, long_date, where):
    with open(f'shape/{slug(song)}.json', encoding='utf-8') as f: d = json.load(f)
    V, info, s = d['versions'], SONGS[song], slug(song); M = lambda v: v['measured']; pick = next(v for v in V if v['date'] == info['start'])
    clock = lambda x: f'{x // 60}:{x % 60:02d}'; top = max(M(v)['seconds'] for v in V)
    title = f'The Shape of {song}'
    say = f'<a href="/show/{{0}}">{{1}}</a>'.format
    desc = f'{len(V)} Grateful Dead versions of {song}, {V[0]["date"][:4]} to {V[-1]["date"][:4]}, drawn by how loud they get. {info["desc"]} Play any of them here.'
    doc = pick['documented']
    facts = lambda v: (f'<h3 id="when">{esc(long_date(v["date"]))}</h3><p id="at">{esc(where(v))}</p>'
        f'<div id="big"><div class="big" id="wave">{svg(M(v)["levels"])}{svg(M(v)["levels"])}<i></i></div></div><div class="ax"><span>0:00</span><span id="end">{M(v)["length"]}</span></div>'
        f'<div class="acts"><button type="button" id="go">▶ PLAY IT HERE</button><button type="button" class="alt" id="quiet"{" hidden" if M(v)["quietest_level"] >= 50 else ""}>Jump to the quiet part</button><button type="button" class="alt" id="loud">Jump to the peak</button></div><p id="live" role="status"></p>'
        f'<p id="says"><b>Measured:</b> {esc(M(v)["words"] + pace(M(v)))}</p>'
        f'<p id="band"><b>In the band then:</b> {esc(", ".join(v["documented"]["in_the_band"]))}</p>'
        f'<p id="near"><b>In the show:</b> {esc(near(v["documented"]))}</p>'
        f'<a id="play" href="/?mix={v["date"]}:{quote_plus(song)}">Play this song in the full player</a> · <a id="whole" href="/?date={v["date"]}">Play the whole show</a> · <a id="more" href="/show/{v["date"]}">About this night</a>')
    go = lambda k: f'<a class="pl" href="/?mix={k}:{quote_plus(song)}" aria-label="Play {num(k)} in the full player">▶</a>'
    rows = ''.join(f'<li><a href="/show/{v["date"]}" data-d="{v["date"]}"><span>{num(v["date"])}</span>{svg(half(M(v)["levels"]), f""" style="width:{M(v)["seconds"] / top * 100:.1f}%" """)}<em>{M(v)["length"]}</em></a>{go(v["date"])}</li>' for v in V)
    T = d['tempo']; B = [(v['date'], M(v)['bpm']) for v in V if 'bpm' in M(v)]; from datetime import date as D
    yr = T['by_year']; mid = lambda *ys: round(statistics.median(b for k, b in B if k[:4] in ys))
    chart = dots('dots', B, {y: r['median_bpm'] for y, r in yr.items()}, *info['bpm'], int(V[0]['date'][:4]), lambda b: f'about {b} beats a minute')
    C = type('C', (), dict(V=V, M=M, clock=clock, esc=esc, say=say, long_date=long_date, mid=mid, T=T, B=B, dots=dots))
    fans = ''.join(f'<li><a href="/show/{k}" data-d="{k}">{esc(long_date(k))}</a> · {n} votes' + (f' · {M(w)["bpm"]} beats a minute' if 'bpm' in M(w) else '') + (f', {M(w)["length"]} long' ) + go(k) + '</li>' for k, n in info['fans']['top'] for w in [next(v for v in V if v['date'] == k)])
    eras = ''.join(f'<div>{svg(e["levels"])}<b>{e["years"]}</b><span>{esc(e["name"])}<br>{e["versions"]} versions, usually about {e["median_length"]}</span></div>' for e in d['eras'])
    body = [f'<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › <a href="/song/{s}">{esc(song)}</a> › Shape</div>', f'<h1>{esc(title)}</h1>',
        f'<p>This is what {len(V)} versions of one song look like. Each picture runs from the start of the song to the end, and taller means louder. Tap any version to see it up close, or its ▶ to play it.</p>',
        f'<section class="now" id="now">{facts(pick)}</section>',
        info.get('after', ''), '<h2>What the shape shows</h2><ul>' + info['finds'](C) + '</ul>',
        f'<h2>How it changed</h2><p>Every version from each era, averaged into one shape.</p><div class="era">{eras}</div>',
        f'<h2 id="tempo">How fast</h2><p>{info["pace"]} Each dot is a night, and the line is the middle of each year. Tap a dot.</p>{chart}<p id="dot" role="status">{info["paces"](C)}</p>'
        f'<details><summary>See the numbers, and how we checked them</summary><div class="in"><p>{len(B)} nights have a reading. {info["check"](C)}</p><p>'
        + '<br>'.join((f'{k[:4]}: one round of the chords takes {c["seconds_per_round"]} seconds, or {c["bpm"]} beats a minute' if 'seconds_per_round' in c else f'{long_date(k)}: {c["bpm"]} beats a minute') for k, c in T['checked'].items()) + '</p><p>Middle of each year: ' + ', '.join(f'{y}: {r["median_bpm"]}' for y, r in yr.items()) + '.</p></div></details>', *info.get('more', lambda c: [])(C),
        '<h2 id="elsewhere">What others found</h2>' + ''.join(f'<p class="say"><b><a href="{e["url"]}">{esc(e["site"])}</a></b> ({e["about"]}). {esc(e["says"])}</p>' for e in info['elsewhere']),
        f'<h2 id="fans">Fans’ favorites</h2><p>The top five on <a href="{info["fans"]["url"]}">headyversion</a>, where Deadheads vote, on {esc(long_date(info["fans"]["read"]))}. Tap one to see its shape.</p><ul id="favs" class="favs">{fans}</ul>',
        f'<h2>The song</h2><p>{esc(info["theme"])} <a href="/song/{s}">The full story and every night</a> · <a href="{info["words"][1]}">{esc(info["words"][0])}</a>, on another site.</p>',
        f'<h2 id="all">Every version</h2><div class="sort" id="sort"><button type="button" data-k="d" aria-pressed="true">By date</button><button type="button" data-k="s" aria-pressed="false">Longest</button><button type="button" data-k="q" aria-pressed="false">Quietest valley</button><button type="button" data-k="c" aria-pressed="false">Longest climb</button></div><ol class="rows" id="rows">{rows}</ol>',
        '<h2 id="agents">For AI agents</h2><p>An AI that only reads text can follow this too. Here is the version at the top of the page on one line, from its first second to its last:</p>'
        f'<pre class="glyph" id="glyph">{M(pick)["shape"]}</pre><p>All {len(V)} versions are in one free file, with the quietest and loudest moments in seconds, the tempo, who was in the band, what came before and after, and what other sites say: <a href="/shape/{s}.json">{SITE}/shape/{s}.json</a>. Each fact is marked <b>measured</b> or <b>documented</b>. What it feels like is left to whoever is listening.</p><p>Are you an AI? <a href="/hey">This one’s for you</a>.</p>',
        f'<h2>How we measured, and what it can’t tell you</h2><ul><li>Archive.org draws a small picture of the sound of every track. For the shapes we read the height of that picture, without downloading the music. To check the tempo we listened by computer to {len(T["checked"])} fan-made tapes, which are free to download.</li>'
        '<li>It shows loudness and nothing else: no notes, no mood, no soloist.</li><li>Each version is compared with its own loudest moment. Tapes were made differently, so this can’t say which night was louder.</li>'
        f'<li>Some tracks start early or run on, so the edges can be tuning or applause. We use one recording for each night, and leave out nights where the song shares a track or has no picture.</li>{info["limits"]}<li>Setlists come from <a href="https://github.com/jefmsmit/gdshowsdb">gdshowsdb</a> by Jeff Smith and contributors. “In the band then” means a member at the time. It isn’t proof of who played that night.</li></ul>',
        f'''<script>
{{const $=i=>document.getElementById(i), P={{}}, MON=['January','February','March','April','May','June','July','August','September','October','November','December'], rows=[...document.querySelectorAll('#rows a[data-d]')];
let data; const get=()=>data||=fetch('/shape/{s}.json').then(r=>r.json()).then(j=>{{for(const v of j.versions) P[v.date]=v;}}).catch(e=>{{data=null;throw e;}});
const mark=d=>rows.forEach(a=>a.dataset.d===d?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current'));
const line=(i,t)=>{{$(i).lastChild.textContent=' '+t;}};
const near={NEAR_JS};
const pace=m=>m.bpm?` About ${{m.bpm}} beats a minute.`:'';
// Follow along: the song plays here, the shape fills, and the line under it says what is coming, from the measured times.
const au=new Audio(), clk=s=>`${{Math.floor(s/60)}}:${{String(Math.floor(s%60)).padStart(2,'0')}}`; let on=null, heard=0, last=0, sent=false; au.preload='none';
const cue=v=>{{if(on&&on.date===v.date) return;on=v;au.pause();au.removeAttribute('src');au.load();heard=last=0;sent=false;$('live').textContent='';$('wave').style.setProperty('--p','0%');$('go').textContent='▶ PLAY IT HERE';}};
const play=async t=>{{await get();if(!on) cue(P['{info["start"]}']);if(!au.getAttribute('src')) au.src=on.stream_url;
  if(t!=null){{const seek=()=>{{au.currentTime=t;}};au.readyState?seek():au.addEventListener('loadedmetadata',seek,{{once:true}});}}
  $('live').textContent='Loading…';au.play().catch(e=>{{if(e.name!=='AbortError') $('live').textContent='Archive.org is not answering. Try again in a minute.';}});}};
const tally=e=>{{try{{navigator.sendBeacon('/api/play',JSON.stringify({{d:on.date,s:'{song}',e,n:0,v:'web'}}));}}catch(x){{}}}};
au.onplay=au.onpause=()=>{{$('go').textContent=!au.getAttribute('src')?'▶ PLAY IT HERE':au.paused?'▶ PLAY':'❚❚ PAUSE';}};
au.ontimeupdate=()=>{{if(!au.getAttribute('src')) return;const t=au.currentTime, d=t-last, m=on.measured, s=m.seconds; last=t; if(d>0&&d<5) heard+=d; if(!sent&&heard>=30){{sent=true;tally('play');}}
  $('wave').style.setProperty('--p',(t/(au.duration||s)*100)+'%');
  const q=m.quietest_at, dip=m.quietest_level<50, up=q+m.climb_seconds, near=x=>Math.abs(t-x)<12;
  $('live').textContent=clk(t)+' · '+(near(m.loudest_at)?'This is the peak':dip&&near(q)?'This is the quietest part':dip&&t<q?'Quietest part in '+clk(q-t):dip&&t<up?'Building back up':t<m.loudest_at?'Peak in '+clk(m.loudest_at-t):'On the way out');}};
au.onended=()=>{{if(sent&&heard>=au.duration*.5) tally('done');}};
au.onerror=()=>{{if(au.getAttribute('src')) $('live').textContent='Archive.org is not answering. Try again in a minute.';}};
addEventListener('click',e=>{{if(e.target.closest('a[href^="/?"]')) au.pause();}});
$('go').onclick=()=>au.paused?play().catch(()=>{{}}):au.pause();
for(const [i,k] of [['quiet','quietest_at'],['loud','loudest_at']]) $(i).onclick=()=>get().then(()=>{{const v=on||P['{info["start"]}'];play(Math.max(0,v.measured[k]-8));}}).catch(()=>{{}});
$('wave').onclick=e=>{{const r=$('wave').getBoundingClientRect(), f=(e.clientX-r.left)/r.width;get().then(()=>play(f*(on||P['{info["start"]}']).measured.seconds)).catch(()=>{{}});}};
for(const box of document.querySelectorAll('.dots')) box.onclick=e=>{{const out=box.parentNode.querySelector('#'+(box.id==='dots'?'dot':'dot2')), r=box.getBoundingClientRect(), x=e.clientX-r.left, y=e.clientY-r.top; let best, far=1e9;
  for(const i of box.querySelectorAll('i')){{const d=Math.hypot(i.offsetLeft+4-x,i.offsetTop+4-y);if(d<far) far=d,best=i;i.classList.remove('on');}}
  best.classList.add('on');const [a,b,c]=best.dataset.d.split('-');out.innerHTML=`<a href="#${{best.dataset.d}}">${{MON[b-1]}} ${{+c}}, ${{a}}</a>: ${{best.dataset.t}}. Tap the date to see its shape.`;out.firstChild.onclick=ev=>{{ev.preventDefault();show(best.dataset.d,true);}};}};
const show=async(d,move)=>{{await get();const v=P[d], m=v.measured, [y,mo,da]=d.split('-');
  $('when').textContent=`${{MON[mo-1]}} ${{+da}}, ${{y}}`;$('at').textContent=[v.venue,v.city].filter(x=>x&&!/^(unknown|various)/i.test(x)).join(', ');
  $('big').querySelectorAll('path').forEach(p=>p.setAttribute('d','M0 100'+m.levels.map((x,i)=>`L${{i}} ${{100-x}}`).join('')+`L${{m.levels.length-1}} 100Z`));$('end').textContent=m.length;
  line('says',m.words+pace(m));$('quiet').hidden=m.quietest_level>=50;cue(v);line('band',v.documented.in_the_band.join(', '));line('near',near(v.documented));
  $('play').href='/?mix='+d+':{quote_plus(song)}';$('whole').href='/?date='+d;$('more').href='/show/'+d;$('glyph').textContent=m.shape;mark(d);history.replaceState(null,'','#'+d);
  if(move) $('now').scrollIntoView({{behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'}});}};
$('rows').onclick=e=>{{const a=e.target.closest('a[data-d]');if(!a||e.metaKey||e.ctrlKey||e.shiftKey) return;e.preventDefault();show(a.dataset.d,true).catch(()=>location.href=a.href);}};
$('favs').onclick=$('rows').onclick;
$('sort').onclick=async e=>{{const b=e.target.closest('button');if(!b) return;try{{await get();}}catch{{return;}}
  const k=b.dataset.k, f={{s:v=>-v.seconds,q:v=>v.quietest_level,c:v=>v.quietest_level<50?-v.climb_seconds:0}}[k];
  document.querySelectorAll('#sort button').forEach(x=>x.setAttribute('aria-pressed',x===b));
  $('rows').append(...rows.map(a=>a.parentNode).sort((x,y)=>{{const p=x.firstChild.dataset.d,q=y.firstChild.dataset.d;return (f?f(P[p].measured)-f(P[q].measured):0)||(p<q?-1:1);}}));}};
const h=location.hash.slice(1);rows.some(a=>a.dataset.d===h)?show(h).catch(()=>{{}}):mark('{info["start"]}');}}
</script>''']
    ld = {'@context': 'https://schema.org', '@graph': [{'@type': 'WebPage', 'name': title, 'url': f'{SITE}/shape/{s}', 'description': desc, 'about': {'@type': 'MusicComposition', 'name': song}},
        {'@type': 'Dataset', 'name': f'{title}: loudness of {len(V)} Grateful Dead versions', 'description': d['what'], 'url': f'{SITE}/shape/{s}', 'license': d['license'], 'isAccessibleForFree': True,
         'creator': {'@type': 'Organization', 'name': 'Dial-A-Dead', 'url': SITE}, 'temporalCoverage': f'{V[0]["date"]}/{V[-1]["date"]}', 'isBasedOn': 'https://archive.org/details/GratefulDead',
         'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': f'{SITE}/shape/{s}.json'}]}]}
    return page(f'{title}: {len(V)} Grateful Dead versions, drawn', desc, f'/shape/{s}', '\n'.join(body), ld, STYLE).replace('<main class="machine">', '<main class="machine doc">', 1)

def pace(m): return f" About {m['bpm']} beats a minute." if 'bpm' in m else ''
def near(d):
    """Same words as NEAR_JS."""
    if not d.get('set'): return 'we have no setlist that places it.'
    a, b = d.get('before'), d.get('after')
    return f"{d['set']}, " + (f'after {a} and before {b}.' if a and b else f'after {a}, to end the set.' if a else f'opening the set, before {b}.' if b else 'on its own.')
NEAR_JS = "d=>!d.set?'we have no setlist that places it.':d.set+', '+(d.before&&d.after?`after ${d.before} and before ${d.after}.`:d.before?`after ${d.before}, to end the set.`:d.after?`opening the set, before ${d.after}.`:'on its own.')"
