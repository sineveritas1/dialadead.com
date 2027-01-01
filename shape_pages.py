"""shape_pages.py: draws /shape/morning-dew from shape/morning-dew.json (see build_shape.py). Run by build_pages.py."""
import json, statistics
from urllib.parse import quote_plus

STYLE = '''<style>
.wave{display:block;width:100%;fill:var(--a)}#big .wave{height:150px}.now{background:var(--well);box-shadow:var(--well-sh);border-radius:22px;padding:16px 18px;scroll-margin-top:12px}
#more{display:inline-block;padding:8px 4px;white-space:nowrap}.now h3{margin:0;font-size:18px}.doc .now p{margin:6px 0 0}.now .ax{margin:4px 0 8px}.now .play{margin:14px 0 2px}.now ul{margin:10px 0 0}.now b{color:var(--ink)}
.era{display:grid;grid-template-columns:1fr 1fr;gap:12px}.era div{background:var(--key);box-shadow:var(--key-sh);border-radius:16px;padding:12px 14px}.era .wave{height:58px;fill:var(--b)}.era b{display:block;color:var(--ink);line-height:1.35}.era span{font-size:13px;color:var(--dim)}
.sort{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}.sort button{background:var(--key);color:var(--ink);box-shadow:var(--key-sh);font-size:13px;padding:9px 14px;border-radius:14px}.sort button[aria-pressed=true]{background:var(--gloss),var(--a);color:var(--on)}
.doc .rows{list-style:none;padding:8px 12px;background:var(--well);box-shadow:var(--well-sh);border-radius:18px}.doc .rows li{margin:0}.doc .rows a{display:grid;grid-template-columns:78px 1fr 44px;gap:10px;align-items:end;padding:5px 2px;text-decoration:none;color:var(--txt);font-size:13px;border-bottom:1px solid var(--line)}
.rows .wave{height:26px;fill:var(--c)}.rows a:hover .wave,.rows a[aria-current] .wave{fill:var(--a)}.rows a[aria-current]{color:var(--ink);font-weight:700}.rows em{font-style:normal;text-align:right;color:var(--dim)}
.doc pre.glyph{white-space:pre;font-size:clamp(7px,1.9vw,13px);letter-spacing:0;line-height:1.3}html.read .rows .wave,html.read .wave{fill:var(--c)}@media(max-width:480px){.era{grid-template-columns:1fr}}
</style>
'''
# What the lyrics are about, in our words. Never the lyrics themselves: they are under copyright.
SONGS = {'Morning Dew': {'theme': 'Bonnie Dobson wrote it in Los Angeles after an evening of talk about nuclear war, with the film “On the Beach” in mind. Two people, the last ones left, talk about what they can and can’t hear outside.',
                         'start': '1977-05-08', 'words': ('The Annotated Grateful Dead Lyrics', 'https://artsites.ucsc.edu/GDead/agdl/')}}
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
    valley = [v for v in V if M(v)['quietest_level'] < 50]; late = [v for v in V if v['date'] >= '1968']; dips = [v for v in late if M(v)['quietest_level'] < 50]
    spot = statistics.median(M(v)['quietest_at'] / M(v)['seconds'] for v in dips)
    first = [v for v in V if v['date'] < '1968']; flat = sum(M(v)['quietest_level'] >= 50 for v in first)
    climb = max(valley, key=lambda v: M(v)['climb_seconds']); title = f'The Shape of {song}'
    say = f'<a href="/show/{{0}}">{{1}}</a>'.format
    desc = f'{len(V)} Grateful Dead versions of {song}, 1967 to 1995, drawn by how loud they get. See the valley, the climb and how the song changed, then play any of them.'
    doc = pick['documented']
    facts = lambda v: (f'<h3 id="when">{esc(long_date(v["date"]))}</h3><p id="at">{esc(where(v))}</p>'
        f'<div id="big">{svg(M(v)["levels"])}</div><div class="ax"><span>0:00</span><span id="end">{M(v)["length"]}</span></div>'
        f'<p id="says"><b>Measured:</b> {esc(M(v)["words"])}</p>'
        f'<p id="band"><b>In the band then:</b> {esc(", ".join(v["documented"]["in_the_band"]))}</p>'
        f'<p id="near"><b>In the show:</b> {esc(near(v["documented"]))}</p>'
        f'<a class="play" id="play" href="/?mix={v["date"]}:{quote_plus(song)}">▶ PLAY THIS ONE</a> <a id="more" href="/show/{v["date"]}">About this night</a>')
    rows = ''.join(f'<li><a href="/show/{v["date"]}" data-d="{v["date"]}"><span>{num(v["date"])}</span>{svg(half(M(v)["levels"]), f""" style="width:{M(v)["seconds"] / top * 100:.1f}%" """)}<em>{M(v)["length"]}</em></a></li>' for v in V)
    eras = ''.join(f'<div>{svg(e["levels"])}<b>{e["years"]}</b><span>{esc(e["name"])}<br>{e["versions"]} versions, usually about {e["median_length"]}</span></div>' for e in d['eras'])
    body = [f'<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › <a href="/song/{s}">{esc(song)}</a> › Shape</div>', f'<h1>{esc(title)}</h1>',
        f'<p>This is what {len(V)} versions of one song look like. Each picture runs from the start of the song to the end, and taller means louder. Tap any version to see it up close.</p>',
        f'<section class="now" id="now">{facts(pick)}</section>',
        '<h2>What the shape shows</h2><ul>'
        f'<li><b>It has a valley.</b> Since 1968, {len(dips)} of {len(late)} versions drop below half their peak level in the middle, usually about {spot * 100:.0f}% of the way through. Then comes the climb.</li>'
        f'<li><b>The valley wasn’t there at first.</b> In 1967, {flat} of {len(first)} versions never drop that far. They also run about {clock(round(statistics.median(M(v)["seconds"] for v in first)))}, against {clock(round(statistics.median(M(v)["seconds"] for v in late)))} later.</li>'
        f'<li><b>The longest climb</b> we measured is on {say(climb["date"], esc(long_date(climb["date"])))}: about {clock(M(climb)["climb_seconds"])} from the quietest point to near full volume.</li></ul>',
        f'<h2>How it changed</h2><p>Every version from each era, averaged into one shape.</p><div class="era">{eras}</div>',
        f'<h2>The song</h2><p>{esc(info["theme"])} The Dead first played it in January 1967. <a href="/song/{s}">The full story and every night</a> · <a href="{info["words"][1]}">{esc(info["words"][0])}</a>, on another site.</p>',
        f'<h2 id="all">Every version</h2><div class="sort" id="sort"><button type="button" data-k="d" aria-pressed="true">By date</button><button type="button" data-k="s" aria-pressed="false">Longest</button><button type="button" data-k="q" aria-pressed="false">Quietest valley</button><button type="button" data-k="c" aria-pressed="false">Longest climb</button></div><ol class="rows" id="rows">{rows}</ol>',
        '<h2 id="agents">For AI agents</h2><p>An AI that only reads text can follow this too. Here is the version at the top of the page on one line, from its first second to its last:</p>'
        f'<pre class="glyph" id="glyph">{M(pick)["shape"]}</pre><p>All {len(V)} versions are in one free file, with the quietest and loudest moments in seconds, who was in the band, and what came before and after: <a href="/shape/{s}.json">{SITE}/shape/{s}.json</a>. Each fact is marked <b>measured</b> or <b>documented</b>. What it feels like is left to whoever is listening.</p>',
        '<h2>How we measured, and what it can’t tell you</h2><ul><li>Archive.org draws a small picture of the sound of every track. We read the height of that picture. We didn’t download the music.</li>'
        '<li>It shows loudness and nothing else: no notes, no mood, no soloist.</li><li>Each version is compared with its own loudest moment. Tapes were made differently, so this can’t say which night was louder.</li>'
        f'<li>Some tracks start early or run on, so the edges can be tuning or applause. We use one recording for each night, and leave out nights where the song shares a track or has no picture.</li><li>Setlists come from <a href="https://github.com/jefmsmit/gdshowsdb">gdshowsdb</a> by Jeff Smith and contributors. “In the band then” means a member at the time. It isn’t proof of who played that night.</li></ul>',
        f'''<script>
{{const $=i=>document.getElementById(i), P={{}}, MON=['January','February','March','April','May','June','July','August','September','October','November','December'], rows=[...document.querySelectorAll('#rows a')];
let data; const get=()=>data||=fetch('/shape/{s}.json').then(r=>r.json()).then(j=>{{for(const v of j.versions) P[v.date]=v;}}).catch(e=>{{data=null;throw e;}});
const mark=d=>rows.forEach(a=>a.dataset.d===d?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current'));
const line=(i,t)=>{{$(i).lastChild.textContent=' '+t;}};
const near={NEAR_JS};
const show=async(d,move)=>{{await get();const v=P[d], m=v.measured, [y,mo,da]=d.split('-');
  $('when').textContent=`${{MON[mo-1]}} ${{+da}}, ${{y}}`;$('at').textContent=[v.venue,v.city].filter(x=>x&&!/^(unknown|various)/i.test(x)).join(', ');
  $('big').querySelector('path').setAttribute('d','M0 100'+m.levels.map((x,i)=>`L${{i}} ${{100-x}}`).join('')+`L${{m.levels.length-1}} 100Z`);$('end').textContent=m.length;
  line('says',m.words);line('band',v.documented.in_the_band.join(', '));line('near',near(v.documented));
  $('play').href='/?mix='+d+':{quote_plus(song)}';$('more').href='/show/'+d;$('glyph').textContent=m.shape;mark(d);history.replaceState(null,'','#'+d);
  if(move) $('now').scrollIntoView({{behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'}});}};
$('rows').onclick=e=>{{const a=e.target.closest('a');if(!a||e.metaKey||e.ctrlKey||e.shiftKey) return;e.preventDefault();show(a.dataset.d,true).catch(()=>location.href=a.href);}};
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

def near(d):
    """Same words as NEAR_JS."""
    if not d.get('set'): return 'we have no setlist that places it.'
    a, b = d.get('before'), d.get('after')
    return f"{d['set']}, " + (f'after {a} and before {b}.' if a and b else f'after {a}, to end the set.' if a else f'opening the set, before {b}.' if b else 'on its own.')
NEAR_JS = "d=>!d.set?'we have no setlist that places it.':d.set+', '+(d.before&&d.after?`after ${d.before} and before ${d.after}.`:d.before?`after ${d.before}, to end the set.`:d.after?`opening the set, before ${d.after}.`:'on its own.')"
