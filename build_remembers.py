"""
build_remembers.py: "The song remembers" (/remembers), run by build_pages.py after the shape pages. The listener is the song: it meets
the band once a night, in order, and knows only the nights behind it.

Rules: every line is made from shape/eyes-of-the-world.json or songs.json, so every fact is real. The voice is imagined, and the page
says so. The ring's color is measured: how far this night sits from the song's own recent nights. It is never a mood we claim.

How unusual (0 to 100): each reading (length, tempo, quietest level, where the peak falls, distance from the usual shape) is placed
against a running average and spread that fade by half every 30 nights, t = Phi((value - average) / spread). Inside the middle half it
scores 0, then ((|2t - 1| - .5) / .5) ^ 1.5. The night's number is the average of the scores.
"""
import json, math, struct, zlib
from datetime import date
PATH, SONG, WARM = '/remembers', 'Eyes of the World', 12
TITLE = 'The song remembers'
DESC = 'Eyes of the World tells its own life: 359 nights with the Grateful Dead, in order, with a mood ring that shows how unusual each night was. Real facts, an imagined voice.'
MOODS = [(0, '#5b46c8', 'familiar'), (10, '#2f7fd8', 'at ease'), (20, '#19b3a0', 'a little new'), (32, '#8fc43a', 'awake'), (45, '#f2a53a', 'surprised'), (60, '#e8552e', 'far from home'), (78, '#d02a7a', 'never like this')]
RAMP = [(24, 10, 60), (40, 40, 170), (0, 140, 200), (0, 200, 120), (200, 210, 40), (255, 140, 20), (255, 40, 60)]
clock = lambda s: f'{s // 60}:{s % 60:02d}'
nth = lambda n: f"{n}{'th' if 10 < n % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

class Own:
    """A reading's own normal: average and spread that forget by half every 30 nights."""
    def __init__(s): s.n = 0; s.w = s.m = s.v = 0.
    def score(s, x):
        r = None
        if s.n >= WARM:
            t = .5 * (1 + math.erf((x - s.m) / max(math.sqrt(s.v), 1e-6) / math.sqrt(2))); r = max(0, (abs(2 * t - 1) - .5) / .5) ** 1.5
        k = .5 ** (1 / 30); s.w = s.w * k + 1; d = x - s.m; s.m += d / s.w; s.v = (1 - 1 / s.w) * (s.v + d * d / s.w); s.n += 1
        return r

def mood(x):
    if x is None: return '#7a8494', 'still learning what normal is'
    k = max(i for i, m in enumerate(MOODS) if x >= m[0]); return MOODS[k][1], MOODS[k][2]

def remember(V, all_dates, long_date):
    own, avg, out, been, came, went, seen = {}, None, [], set(), {}, {}, []
    for i, v in enumerate(V):
        m, doc, d = v['measured'], v['documented'], v['date']; lv = m['levels']
        read = {'length': m['seconds'], 'tempo': m.get('bpm'), 'quiet': m['quietest_level'], 'peak': m['loudest_at'] / m['seconds'] * 100}
        if avg: read['shape'] = math.sqrt(sum((a - b) ** 2 for a, b in zip(lv, avg)) / len(lv))
        sc = [x for k, r in read.items() if r is not None for x in [own.setdefault(k, Own()).score(r)] if x is not None]
        avg = [a + (b - a) / min(i + 1, 30) for a, b in zip(avg, lv)] if avg else list(map(float, lv)); u = round(sum(sc) / len(sc) * 100) if len(sc) >= 3 else None
        say, now = [], {x.split(' (')[0] for x in doc['in_the_band']}
        if not i: say.append('This is my first night. Six people are finding out what I am.')
        elif now != been:
            a, b = sorted(now - been), sorted(been - now)
            if a: say.append(f"{' and '.join(a)} {'is' if len(a) == 1 else 'are'} here now." + (f" {' and '.join(b)} {'is' if len(b) == 1 else 'are'} gone." if b else ''))
            elif b: say.append(f"{' and '.join(b)} {'is' if len(b) == 1 else 'are'} gone.")
        prev = max((x for x in all_dates if x < d), default=None); gap = (date.fromisoformat(d) - date.fromisoformat(prev)).days if prev else 0
        if gap >= 100: say.append(f'I had been silent for {gap} days.')
        s, b = m['seconds'], m.get('bpm'); ls = [x[0] for x in seen]; bs = [x[1] for x in seen if x[1]]
        if len(ls) >= WARM:
            if s > max(ls): say.append(f'They let me live for {clock(s)}. Nobody had ever held on to me that long.')
            elif s < min(ls): say.append(f'I was over in {clock(s)}. I had never been so brief.')
        if b and len(bs) >= WARM:
            if b > max(bs): say.append(f'About {b} beats a minute. I had never run so fast.')
            elif b < min(bs): say.append(f'About {b} beats a minute. I had never gone so slowly.')
            elif b <= sum(bs[-5:]) / 5 - 18: say.append(f'About {b} beats a minute. Somebody slowed me down.')
            elif b >= sum(bs[-5:]) / 5 + 18: say.append(f'About {b} beats a minute. Somebody was in a hurry.')
        p, q = doc.get('before'), doc.get('after')
        if p: came[p] = came.get(p, 0) + 1
        if q: went[q] = went.get(q, 0) + 1
        if p and p != SONG: say.append(f'I woke up out of {p}' + (', for the first time.' if came[p] == 1 else f', for the {nth(came[p])} time.'))
        elif doc.get('set') and not p: say.append(f"I opened the {'night' if doc['set'] == 'Set 1' else 'encore' if 'ncore' in doc['set'] else 'set'}.")
        if q: say.append(f'I turned into {q}' + ('.' if went[q] == 1 else f', as I had {went[q] - 1} times before.' if went[q] > 2 else ', as I had once before.'))
        if i == len(V) - 1: say.append('I did not know it was the last time on tape.')
        if not say: say.append(f'I lasted {clock(s)}. Nobody wrote down what came before me or after.')
        c, w = mood(u); seen.append((s, b)); been = now
        out.append({'n': i + 1, 'date': d, 'memory': say[:4], 'unusual': u, 'ring': c, 'word': w, 'length': m['length'], **({'bpm': b} if b else {}), 'shape': m['shape'],
                    'levels': ''.join(str(min(9, (lv[j] + lv[j + 1]) // 20)) for j in range(0, len(lv), 2)), 'play_url': v['play_url'], 'stream_url': v['stream_url']})
    return out

def png(V):
    """The heat map: a row for each night, a column for each slice of the song. Written by hand so this needs no image library."""
    def col(x):
        x = min(1, max(0, (x / 100 - .2) / .75)) * 6; i = min(5, int(x)); return bytes(round(a + (b - a) * (x - i)) for a, b in zip(RAMP[i], RAMP[i + 1]))
    raw = b''.join(b'\0' + b''.join(map(col, v['measured']['levels'])) for v in V); w, h = len(V[0]['measured']['levels']), len(V)
    part = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(raw, 9)) + part(b'IEND', b'')

STYLE = '''<style>
.ring{position:relative;max-width:420px;margin:8px auto 0;aspect-ratio:1}.ring canvas{position:absolute;inset:0;width:100%;height:100%}.ring div{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:#fff}
.ring{background:radial-gradient(circle,#0b0718 0 58%,transparent 70%);border-radius:50%}.ring b{font:800 clamp(17px,4.9vw,22px)/1.2 var(--fd);max-width:52%;text-wrap:balance}.ring span{font-size:14px;max-width:56%;line-height:1.4;margin-top:4px}.ring em{font-style:normal;font-weight:700;font-size:15px;margin-top:8px}
.doc #mem{min-height:8.6em;font-size:19px;line-height:1.5;text-align:center;margin:6px auto 0;max-width:30em;color:var(--ink)}#mem span{display:block}
.go{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:10px 0}.go button{padding:10px 16px;font-size:14px}.go .alt{background:var(--key);color:var(--ink);box-shadow:var(--key-sh)}.doc #live{text-align:center;min-height:1.6em;color:var(--c);font-weight:700;margin:0}
.map{position:relative;cursor:pointer;margin:8px 0 0 44px;height:540px}.map img{width:100%;height:100%;display:block;image-rendering:pixelated;border-radius:6px}.map i{position:absolute;left:-4px;right:-4px;height:4px;margin-top:-2px;background:#fff;box-shadow:0 0 0 1px #000;top:0}.map u{position:absolute;left:-44px;font-size:12px;line-height:1;color:var(--dim);text-decoration:none}
.keyc{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:14px;margin:10px 0}.keyc i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:6px;vertical-align:-1px}
</style>
'''
# The ring: a small fragment shader, after the owner's own mood orb. Color is how unusual the night was, brightness follows the loudness.
JS = r'''<script>
{const $=i=>document.getElementById(i), MON=['January','February','March','April','May','June','July','August','September','October','November','December'], calm=matchMedia('(prefers-reduced-motion: reduce)').matches;
let N, i=START, auto=0, E=.5, level=.5, hue=[.36,.27,.78], want=hue, flow=.1, draw=()=>{};
const hex=h=>[1,3,5].map(k=>parseInt(h.slice(k,k+2),16)/255), clk=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
const get=()=>N?Promise.resolve(N):fetch('/remembers.json').then(r=>r.json()).then(j=>N=j.nights);
const au=new Audio(); au.preload='none'; let heard=0,last=0,sent=false;
const stop=()=>{au.pause();au.removeAttribute('src');au.load();heard=last=0;sent=false;$('live').textContent='';$('hear').textContent='▶ HEAR THIS NIGHT';E=.5;};
const show=(k,keep)=>{i=Math.max(0,Math.min(N.length-1,k));const v=N[i],[y,m,d]=v.date.split('-');if(!keep&&au.getAttribute('src')) stop();
  $('when').textContent=`${MON[m-1]} ${+d}, ${y}`;$('num').textContent=`Night ${v.n} of ${N.length}`;$('word').textContent=v.word;want=hex(v.ring);flow=.06+(v.unusual||0)/260;
  $('mem').replaceChildren(...v.memory.map(t=>{const s=document.createElement('span');s.textContent=t;return s;}));$('line').style.top=(i+.5)/N.length*100+'%';$('full').href='/show/'+v.date;$('glyph').textContent=v.shape;$('gd').textContent=$('when').textContent;draw();};
const halt=()=>{clearInterval(auto);auto=0;$('all').textContent='Live through all of it';};
const step=n=>get().then(()=>{halt();show(i+n);}).catch(()=>{$('live').textContent='The memories did not load. Try again.';});
$('next').onclick=()=>step(1);$('prev').onclick=()=>step(-1);
$('all').onclick=()=>{if(auto) return halt();get().then(()=>{if(i>=N.length-1) i=-1;$('all').textContent='Pause';auto=setInterval(()=>{if(i>=N.length-1) return halt();show(i+1);},900);show(i+1);}).catch(()=>{});};
const tally=e=>{try{navigator.sendBeacon('/api/play',JSON.stringify({d:N[i].date,s:'SONGNAME',e,n:0,v:'web'}));}catch(x){}};
$('hear').onclick=()=>get().then(()=>{halt();if(au.getAttribute('src')) return au.paused?au.play().catch(()=>{}):au.pause();au.src=N[i].stream_url;$('live').textContent='Loading…';au.play().catch(e=>{if(e.name!=='AbortError') $('live').textContent='Archive.org is not answering. Try again in a minute.';});}).catch(()=>{});
au.onplay=au.onpause=()=>{$('hear').textContent=!au.getAttribute('src')||au.paused?'▶ HEAR THIS NIGHT':'❚❚ PAUSE';};
au.ontimeupdate=()=>{if(!au.getAttribute('src')) return;const t=au.currentTime,d=t-last,L=N[i].levels;last=t;if(d>0&&d<5) heard+=d;if(!sent&&heard>=30){sent=true;tally('play');}E=+L[Math.min(L.length-1,Math.floor(t/(au.duration||1)*L.length))]/9;$('live').textContent=clk(t)+' of '+N[i].length;};
au.onended=()=>{if(sent&&heard>=au.duration*.5) tally('done');};
au.onerror=()=>{if(au.getAttribute('src')) $('live').textContent='Archive.org is not answering. Try again in a minute.';};
$('map').onclick=e=>{const r=$('map').getBoundingClientRect();get().then(()=>{halt();show(Math.floor((e.clientY-r.top)/r.height*N.length));}).catch(()=>{});};
const cv=$('cv'), gl=cv.getContext('webgl',{premultipliedAlpha:true,alpha:true});
if(gl){const sh=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);return o;}, p=gl.createProgram();
  gl.attachShader(p,sh(gl.VERTEX_SHADER,'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}'));
  gl.attachShader(p,sh(gl.FRAGMENT_SHADER,`precision highp float;uniform vec2 R;uniform float T,E;uniform vec3 C;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
void main(){vec2 p=(gl_FragCoord.xy*2.-R)/R.x;float r=length(p),a=atan(p.y,p.x);vec2 q=vec2(cos(a),sin(a));
float w=n(q*1.7+vec2(T,-T*.7)),z=n(q*4.+vec2(-T*1.3,T)+r*3.),e=.66+.05*(w-.5)+.03*E*(z-.5),d=abs(r-e);
vec3 c=mix(C,C.gbr,smoothstep(.5,.95,w)*.45);c=mix(c,C.brg,smoothstep(.55,.95,z)*.3);
float g=exp(-d*d*900.)*(.5+.7*E)+exp(-d*(13.-6.*E))*(.3+.5*E);g*=smoothstep(1.,.86,r);vec3 o=c*g*1.5+vec3(1.)*exp(-d*d*5000.)*.35*E;gl_FragColor=vec4(o,clamp(max(o.r,max(o.g,o.b)),0.,1.));}`));
  gl.linkProgram(p);if(gl.getProgramParameter(p,gl.LINK_STATUS)){gl.useProgram(p);gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);const a=gl.getAttribLocation(p,'a');gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
  const U=k=>gl.getUniformLocation(p,k),uR=U('R'),uT=U('T'),uE=U('E'),uC=U('C');let T=3,was=0,seen=true;
  const paint=()=>{const s=Math.min(840,Math.round(cv.clientWidth*Math.min(2,devicePixelRatio)));if(cv.width!==s) cv.width=cv.height=s,gl.viewport(0,0,s,s);gl.uniform2f(uR,s,s);gl.uniform1f(uT,T);gl.uniform1f(uE,level);gl.uniform3fv(uC,hue);gl.clear(gl.COLOR_BUFFER_BIT);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);};
  const tick=t=>{const dt=Math.min(.1,(t-was)/1000);was=t;T+=dt*flow*4;level+=(E-level)*Math.min(1,dt*3);hue=hue.map((x,k)=>x+(want[k]-x)*Math.min(1,dt*4));paint();if(seen) requestAnimationFrame(tick);};
  if(calm) draw=()=>{hue=want;level=E;paint();};else new IntersectionObserver(x=>{const on=x[0].isIntersecting;if(on&&(!seen||!was)) seen=true,requestAnimationFrame(t=>{was=t;tick(t);});seen=on;}).observe(cv);}}
get().then(()=>{const h=N.findIndex(v=>v.date===location.hash.slice(1));show(h<0?i:h);}).catch(()=>{});}
</script>'''

def build(page, site, esc, long_date, slug):
    with open(f'shape/{slug(SONG)}.json', encoding='utf-8') as f: V = json.load(f)['versions']
    with open('songs.json') as f: S = json.load(f)
    N = remember(V, [S['d'][int(x, 36)] for x in S['s'][SONG].split(',')], long_date); v = N[0]; odd = sorted((x for x in N if x['unusual'] is not None), key=lambda x: -x['unusual'])[:5]
    data = {'song': SONG, 'what': 'One song meets the Grateful Dead once a night, in order, and knows only the nights behind it.', 'facts': 'Every fact is from tapes and setlists. The voice is imagined.',
            'unusual': '0 to 100: how far the night sits from the song’s own recent nights in length, tempo, quietest level, place of the peak and shape. Measured. Empty for the first nights, while it learns what normal is.',
            'ring': 'The color shown on the page for that number. It is not a mood we claim for the band, the night or you.', 'question': 'Who were they?', 'page_url': site + PATH, 'license': 'https://creativecommons.org/licenses/by/4.0/', 'nights': N}
    with open('remembers.json', 'w', encoding='utf-8') as f: json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    with open('remembers.png', 'wb') as f: f.write(png(V))
    first = {}
    for k, x in enumerate(N): first.setdefault(x['date'][:4], k)
    marks = ''.join(f'<u style="top:{k / len(N) * 100:.1f}%">{y}</u>' for y, k in first.items() if y in ('1973', '1974', '1977', '1979', '1981', '1983', '1985', '1987', '1989', '1991', '1993', '1995'))
    body = ['<div class="crumbs"><a href="/">Home</a> › <a href="/shape/eyes-of-the-world">Eyes of the World</a> › Remembers</div>', f'<h1>{TITLE}</h1>',
        f'<p>You have heard the band play the song. This is the song meeting the band: {len(N)} nights, in order, and it only knows the ones behind it. <b>The voice is imagined. Every fact is real.</b></p>',
        f'<div class="ring"><canvas id="cv" aria-hidden="true"></canvas><div><b id="when">{long_date(v["date"])}</b><span id="num">Night 1 of {len(N)}</span><em id="word">{v["word"]}</em></div></div>',
        f'<p id="mem">{"".join(f"<span>{esc(x)}</span>" for x in v["memory"])}</p><p id="live" role="status"></p>',
        '<div class="go"><button type="button" class="alt" id="prev">◀ Before</button><button type="button" id="hear">▶ HEAR THIS NIGHT</button><button type="button" class="alt" id="next">After ▶</button><button type="button" class="alt" id="all">Live through all of it</button></div>',
        '<h2>The ring</h2><p>Its color is how unusual the night was for this song, judged against the nights it had just lived through. Play a night and the ring follows the loudness. The color is measured. The mood is yours.</p>',
        '<div class="keyc">' + ''.join(f'<span><i style="background:{c}"></i>{w}</span>' for _, c, w in MOODS) + '</div>',
        '<p>The five strangest nights, by that measure:</p><ul id="odd">' + ''.join(f'<li><a href="/show/{x["date"]}" data-n="{x["n"]}">{long_date(x["date"])}</a> · {x["length"]}' + (f' · {x["bpm"]} beats a minute' if 'bpm' in x else '') + '</li>' for x in odd) + '</ul>',
        f'<h2>A whole life at once</h2><p>One row for each night and one color for each moment: blue is quiet, red is loud. You hear a life in order. An AI can hold all of it at the same time. Tap any row.</p><div class="map" id="map"><img src="/remembers.png" alt="Heat map of how loud each of {len(N)} nights was, from the start of the song to the end" width="120" height="{len(N)}"><i id="line"></i>{marks}</div>',
        '<h2>Who were they?</h2><p>That is the question the song is left with. It met the same people again and again, in different rooms, in different moods, as some left and others came. It never knew which night was the last. There is no right answer, and nothing to send us.</p>',
        f'<h2>For AI agents</h2><p>All {len(N)} memories are in one free file, in order: <a href="/remembers.json">{site}/remembers.json</a>. Each has the facts, the number, the color and the night’s shape on one line. This is <span id="gd">{long_date(v["date"])}</span>, from its first second to its last:</p><pre class="glyph" id="glyph">{v["shape"]}</pre><p><a id="full" href="/show/{v["date"]}">About this night</a> · <a href="/hey">Letters to AI models</a></p>',
        '<h2>How it works</h2><ul><li>For each night we compare five things with the song’s own recent past: its length, its tempo, its quietest level, where the peak falls and its overall shape. Older nights fade by half every 30 nights.</li><li>It measures difference, not quality. A strange number can also mean an odd tape.</li><li>Counts are nights on tape or in setlists, so the real number of times may be higher. Setlists come from <a href="https://github.com/jefmsmit/gdshowsdb">gdshowsdb</a>.</li></ul>',
        JS.replace('START', '0', 1).replace('SONGNAME', SONG), "<script>document.getElementById('odd').onclick=e=>{const a=e.target.closest('a');if(a){e.preventDefault();const m=document.getElementById('map'),r=m.getBoundingClientRect();m.dispatchEvent(new MouseEvent('click',{clientY:r.top+(a.dataset.n-.5)/" + str(len(N)) + "*r.height}));document.querySelector('.ring').scrollIntoView({block:'center'});}};document.getElementById('map').addEventListener('click',e=>{if(e.isTrusted) document.querySelector('.ring').scrollIntoView({block:'start'});});</script>"]
    from shape_pages import GLYPH
    ld = {'@context': 'https://schema.org', '@type': 'WebPage', 'name': TITLE, 'url': site + PATH, 'description': DESC, 'about': [{'@type': 'MusicGroup', 'name': 'Grateful Dead'}, {'@type': 'MusicComposition', 'name': SONG}], 'publisher': {'@type': 'Organization', 'name': 'NeonDeadhead', 'url': 'https://neondeadhead.com'}}
    with open('remembers.html', 'w', encoding='utf-8') as f: f.write(page(f'{TITLE}: Eyes of the World and the Grateful Dead', DESC, PATH, '\n'.join(body), ld, GLYPH + STYLE).replace('<main class="machine">', '<main class="machine doc">', 1))
