"""shape_pages.py: draws /shape/morning-dew from shape/morning-dew.json (see build_shape.py). Run by build_pages.py."""
import json, statistics
from urllib.parse import quote_plus

STYLE = '''<style>
.wave{display:block;width:100%;fill:var(--a)}#big .wave{height:150px}.now{background:var(--well);box-shadow:var(--well-sh);border-radius:22px;padding:16px 18px;scroll-margin-top:12px}
.now h3{margin:0;font-size:18px}.doc .now p{margin:6px 0 0}.now .ax{margin:4px 0 8px}.now .play{margin:14px 0 2px}.now ul{margin:10px 0 0}.now b{color:var(--ink)}
.era{display:grid;grid-template-columns:1fr 1fr;gap:12px}.era div{background:var(--key);box-shadow:var(--key-sh);border-radius:16px;padding:12px 14px}.era .wave{height:58px;fill:var(--b)}.era b{display:block;color:var(--ink);line-height:1.35}.era span{font-size:13px;color:var(--dim)}
.sort{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}.sort button{background:var(--key);color:var(--ink);box-shadow:var(--key-sh);font-size:13px;padding:9px 14px;border-radius:14px}.sort button[aria-pressed=true]{background:var(--gloss),var(--a);color:var(--on)}
.doc .rows{list-style:none;padding:8px 12px;background:var(--well);box-shadow:var(--well-sh);border-radius:18px}.doc .rows li{margin:0}.doc .rows a{display:grid;grid-template-columns:78px 1fr 44px;gap:10px;align-items:end;padding:5px 2px;text-decoration:none;color:var(--txt);font-size:13px;border-bottom:1px solid var(--line)}
.rows .wave{height:26px;fill:var(--c)}.rows a:hover .wave,.rows a[aria-current] .wave{fill:var(--a)}.rows a[aria-current]{color:var(--ink);font-weight:700}.rows em{font-style:normal;text-align:right;color:var(--dim)}
.doc pre.glyph{white-space:pre;font-size:clamp(7px,1.9vw,13px);letter-spacing:0;line-height:1.3}html.read .rows .wave,html.read .wave{fill:var(--c)}@media(max-width:480px){.era{grid-template-columns:1fr}}
.big{position:relative;cursor:pointer;touch-action:pan-y}.big svg+svg{position:absolute;inset:0;clip-path:inset(0 calc(100% - var(--p,0%)) 0 0)}#big .big svg:first-child{opacity:.4}.big i{position:absolute;top:0;bottom:0;left:var(--p,0%);width:2px;background:var(--ink)}
.acts{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:12px}.acts button{padding:10px 16px;font-size:14px}.acts .alt{background:var(--key);color:var(--ink);box-shadow:var(--key-sh)}.doc .now #live{min-height:1.6em;color:var(--c);font-weight:700}
.dots{position:relative;height:220px;margin:6px 0 0 30px;border-bottom:1px solid var(--line);cursor:pointer}.dots svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}.dots path{fill:none;stroke:var(--a);stroke-width:3;vector-effect:non-scaling-stroke;stroke-linejoin:round}
.dots i{position:absolute;width:8px;height:8px;margin:-4px;border-radius:50%;background:var(--c);opacity:.75}.dots i.on{background:var(--ink);opacity:1;width:14px;height:14px;margin:-7px}.dots u{position:absolute;left:-30px;right:0;border-top:1px solid var(--line);font-size:12px;line-height:1;color:var(--dim);text-decoration:none;padding-top:3px}
.axis{margin-left:30px}.doc .axis+p{margin-top:8px}.say{margin:0 0 14px}.say b{color:var(--ink)}
</style>
'''
# What the lyrics are about, in our words. Never the lyrics themselves: they are under copyright.
SONGS = {'Morning Dew': {'theme': 'Bonnie Dobson wrote it in Los Angeles after an evening of talk about nuclear war, with the film “On the Beach” in mind. Two people, the last ones left, talk about what they can and can’t hear outside.',
                         'start': '1977-05-08', 'key': 'D Mixolydian',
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
             'top': [['1977-05-08', 254], ['1972-05-26', 215], ['1987-09-18', 196], ['1974-10-18', 162], ['1977-05-22', 160]]}, 'words': ('The Annotated Grateful Dead Lyrics', 'https://artsites.ucsc.edu/GDead/agdl/')}}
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
        f'<div id="big"><div class="big" id="wave">{svg(M(v)["levels"])}{svg(M(v)["levels"])}<i></i></div></div><div class="ax"><span>0:00</span><span id="end">{M(v)["length"]}</span></div>'
        '<div class="acts"><button type="button" id="go">▶ PLAY IT HERE</button><button type="button" class="alt" id="quiet">Jump to the quiet part</button><button type="button" class="alt" id="loud">Jump to the peak</button></div><p id="live" role="status"></p>'
        f'<p id="says"><b>Measured:</b> {esc(M(v)["words"] + pace(M(v)))}</p>'
        f'<p id="band"><b>In the band then:</b> {esc(", ".join(v["documented"]["in_the_band"]))}</p>'
        f'<p id="near"><b>In the show:</b> {esc(near(v["documented"]))}</p>'
        f'<a id="play" href="/?mix={v["date"]}:{quote_plus(song)}">Open in the full player</a> · <a id="more" href="/show/{v["date"]}">About this night</a>')
    rows = ''.join(f'<li><a href="/show/{v["date"]}" data-d="{v["date"]}"><span>{num(v["date"])}</span>{svg(half(M(v)["levels"]), f""" style="width:{M(v)["seconds"] / top * 100:.1f}%" """)}<em>{M(v)["length"]}</em></a></li>' for v in V)
    T = d['tempo']; B = [(v['date'], M(v)['bpm']) for v in V if 'bpm' in M(v)]; from datetime import date as D
    X = lambda k: (D.fromisoformat(k) - D(1967, 1, 1)).days / (D(1996, 1, 1) - D(1967, 1, 1)).days * 100; Y = lambda b: (100 - b) / 60 * 100
    yr = T['by_year']; mid = lambda *ys: round(statistics.median(b for k, b in B if k[:4] in ys)); line = ''; was = 0
    for y, r in yr.items(): line += f"{'L' if int(y) - was == 1 else 'M'}{X(y + '-07-01'):.1f} {Y(r['median_bpm']):.1f}"; was = int(y)
    chart = ('<div class="dots" id="dots" role="img" aria-label="Beats a minute for each night, 1967 to 1995. The numbers by year are below.">' + ''.join(f'<u style="top:{Y(b):.1f}%">{b}</u>' for b in (90, 70, 50))
             + f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="{line}"/></svg>' + ''.join(f'<i data-d="{k}" data-b="{b}" style="left:{X(k):.1f}%;top:{Y(b):.1f}%"></i>' for k, b in B) + '</div>'
             '<div class="ax axis"><span>1967</span><span>1974</span><span>1981</span><span>1988</span><span>1995</span></div>')
    fans = ''.join(f'<li><a href="/show/{k}" data-d="{k}">{esc(long_date(k))}</a> · {n} votes' + (f' · {M(w)["bpm"]} beats a minute' if 'bpm' in M(w) else '') + (f', {M(w)["length"]} long' ) + '</li>' for k, n in info['fans']['top'] for w in [next(v for v in V if v['date'] == k)])
    eras = ''.join(f'<div>{svg(e["levels"])}<b>{e["years"]}</b><span>{esc(e["name"])}<br>{e["versions"]} versions, usually about {e["median_length"]}</span></div>' for e in d['eras'])
    body = [f'<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Connections</a> › <a href="/song/{s}">{esc(song)}</a> › Shape</div>', f'<h1>{esc(title)}</h1>',
        f'<p>This is what {len(V)} versions of one song look like. Each picture runs from the start of the song to the end, and taller means louder. Tap any version to see it up close.</p>',
        f'<section class="now" id="now">{facts(pick)}</section>',
        '<h2>What the shape shows</h2><ul>'
        f'<li><b>It has a valley.</b> Since 1968, {len(dips)} of {len(late)} versions drop below half their peak level in the middle, usually about {spot * 100:.0f}% of the way through. Then comes the climb.</li>'
        f'<li><b>The valley wasn’t there at first.</b> In 1967, {flat} of {len(first)} versions never drop that far. They also run about {clock(round(statistics.median(M(v)["seconds"] for v in first)))}, against {clock(round(statistics.median(M(v)["seconds"] for v in late)))} later.</li>'
        f'<li><b>The longest climb</b> we measured is on {say(climb["date"], esc(long_date(climb["date"])))}: about {clock(M(climb)["climb_seconds"])} from the quietest point to near full volume.</li></ul>',
        f'<h2>How it changed</h2><p>Every version from each era, averaged into one shape.</p><div class="era">{eras}</div>',
        f'<h2 id="tempo">How fast</h2><p>It was quick in 1967, going by the one tape we could time. It slowed until the early ’70s, then slowly picked up again. Each dot is a night, and the line is the middle of each year. Tap a dot.</p>{chart}<p id="dot" role="status">1969: about {mid("1969")} beats a minute. 1972 to 1974: about {mid("1972", "1973", "1974")}. 1993 to 1995: about {mid("1993", "1994", "1995")}.</p>'
        f'<details><summary>See the numbers, and how we checked them</summary><div class="in"><p>{len(B)} nights have a reading. Archive.org made most of them with a program called Essentia, which often counts this song double. So we timed how long the chords take to come round again on {len(T["checked"])} fan-made tapes. It is {json.load(open("shape/tempo.json"))[song]["beats_per_round"]} beats every time, from 1967 to 1994, which shows what the real count is.</p><p>'
        + '<br>'.join(f'{k[:4]}: one round of the chords takes {c["seconds_per_round"]} seconds, or {c["bpm"]} beats a minute' for k, c in T['checked'].items()) + '</p><p>Middle of each year: ' + ', '.join(f'{y}: {r["median_bpm"]}' for y, r in yr.items()) + '.</p></div></details>',
        '<h2 id="elsewhere">What others found</h2>' + ''.join(f'<p class="say"><b><a href="{e["url"]}">{esc(e["site"])}</a></b> ({e["about"]}). {esc(e["says"])}</p>' for e in info['elsewhere']),
        f'<h2 id="fans">Fans’ favorites</h2><p>The top five on <a href="{info["fans"]["url"]}">headyversion</a>, where Deadheads vote, on {esc(long_date(info["fans"]["read"]))}. Tap one to see its shape.</p><ul id="favs">{fans}</ul>',
        f'<h2>The song</h2><p>{esc(info["theme"])} The Dead recorded it in January 1967, for their first album. <a href="/song/{s}">The full story and every night</a> · <a href="{info["words"][1]}">{esc(info["words"][0])}</a>, on another site.</p>',
        f'<h2 id="all">Every version</h2><div class="sort" id="sort"><button type="button" data-k="d" aria-pressed="true">By date</button><button type="button" data-k="s" aria-pressed="false">Longest</button><button type="button" data-k="q" aria-pressed="false">Quietest valley</button><button type="button" data-k="c" aria-pressed="false">Longest climb</button></div><ol class="rows" id="rows">{rows}</ol>',
        '<h2 id="agents">For AI agents</h2><p>An AI that only reads text can follow this too. Here is the version at the top of the page on one line, from its first second to its last:</p>'
        f'<pre class="glyph" id="glyph">{M(pick)["shape"]}</pre><p>All {len(V)} versions are in one free file, with the quietest and loudest moments in seconds, the tempo, who was in the band, what came before and after, and what other sites say: <a href="/shape/{s}.json">{SITE}/shape/{s}.json</a>. Each fact is marked <b>measured</b> or <b>documented</b>. What it feels like is left to whoever is listening.</p>',
        '<h2>How we measured, and what it can’t tell you</h2><ul><li>Archive.org draws a small picture of the sound of every track. For the shapes we read the height of that picture, without downloading the music. To check the tempo we listened by computer to 11 fan-made tapes, which are free to download.</li>'
        '<li>It shows loudness and nothing else: no notes, no mood, no soloist.</li><li>Each version is compared with its own loudest moment. Tapes were made differently, so this can’t say which night was louder.</li>'
        f'<li>Some tracks start early or run on, so the edges can be tuning or applause. We use one recording for each night, and leave out nights where the song shares a track or has no picture.</li><li>The earliest tape here is labeled January 14, 1967. Some researchers doubt the song was played that day.</li><li>Setlists come from <a href="https://github.com/jefmsmit/gdshowsdb">gdshowsdb</a> by Jeff Smith and contributors. “In the band then” means a member at the time. It isn’t proof of who played that night.</li></ul>',
        f'''<script>
{{const $=i=>document.getElementById(i), P={{}}, MON=['January','February','March','April','May','June','July','August','September','October','November','December'], rows=[...document.querySelectorAll('#rows a')];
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
$('go').onclick=()=>au.paused?play().catch(()=>{{}}):au.pause();
for(const [i,k] of [['quiet','quietest_at'],['loud','loudest_at']]) $(i).onclick=()=>get().then(()=>{{const v=on||P['{info["start"]}'];play(Math.max(0,v.measured[k]-8));}}).catch(()=>{{}});
$('wave').onclick=e=>{{const r=$('wave').getBoundingClientRect(), f=(e.clientX-r.left)/r.width;get().then(()=>play(f*(on||P['{info["start"]}']).measured.seconds)).catch(()=>{{}});}};
$('dots').onclick=e=>{{const r=$('dots').getBoundingClientRect(), x=e.clientX-r.left, y=e.clientY-r.top; let best, far=1e9;
  for(const i of $('dots').querySelectorAll('i')){{const d=Math.hypot(i.offsetLeft+4-x,i.offsetTop+4-y);if(d<far) far=d,best=i;i.classList.remove('on');}}
  best.classList.add('on');const [a,b,c]=best.dataset.d.split('-');$('dot').innerHTML=`<a href="#${{best.dataset.d}}">${{MON[b-1]}} ${{+c}}, ${{a}}</a>: about ${{best.dataset.b}} beats a minute. Tap the date to see its shape.`;$('dot').firstChild.onclick=ev=>{{ev.preventDefault();show(best.dataset.d,true);}};}};
const show=async(d,move)=>{{await get();const v=P[d], m=v.measured, [y,mo,da]=d.split('-');
  $('when').textContent=`${{MON[mo-1]}} ${{+da}}, ${{y}}`;$('at').textContent=[v.venue,v.city].filter(x=>x&&!/^(unknown|various)/i.test(x)).join(', ');
  $('big').querySelectorAll('path').forEach(p=>p.setAttribute('d','M0 100'+m.levels.map((x,i)=>`L${{i}} ${{100-x}}`).join('')+`L${{m.levels.length-1}} 100Z`));$('end').textContent=m.length;
  line('says',m.words+pace(m));cue(v);line('band',v.documented.in_the_band.join(', '));line('near',near(v.documented));
  $('play').href='/?mix='+d+':{quote_plus(song)}';$('more').href='/show/'+d;$('glyph').textContent=m.shape;mark(d);history.replaceState(null,'','#'+d);
  if(move) $('now').scrollIntoView({{behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'}});}};
$('rows').onclick=e=>{{const a=e.target.closest('a');if(!a||e.metaKey||e.ctrlKey||e.shiftKey) return;e.preventDefault();show(a.dataset.d,true).catch(()=>location.href=a.href);}};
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
