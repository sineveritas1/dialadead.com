"""
build_remembers.py: "The song remembers" (/remembers), run by build_pages.py after the shape pages. The listener is the song: it meets
the band once a night, in order, and knows only the nights behind it.

Rules: every line is made from shape/eyes-of-the-world.json or songs.json, so every fact is real. The voice is imagined, and the page
says so. The orb's colors are measured: how far this night sits from the song's own recent nights. They are never a mood we claim.

How unusual (0 to 100): each reading (length, tempo, quietest level, where the peak falls, distance from the usual shape) is placed
against a running average and spread that fade by half every 30 nights, t = Phi((value - average) / spread). Inside the middle half it
scores 0, then ((|2t - 1| - .5) / .5) ^ 1.5. The night's number is the average of the scores.
"""
import json, math, struct, zlib
from datetime import date
PATH, SONG, WARM = '/remembers', 'Eyes of the World', 12
TITLE = 'The song remembers'
DESC = 'Eyes of the World tells its own life: 359 nights with the Grateful Dead, in order, with a liquid orb that shows how unusual each night was. Real facts, an imagined voice.'
MOODS = [(0, 'familiar'), (10, 'at ease'), (20, 'a little new'), (32, 'awake'), (45, 'surprised'), (60, 'far from home'), (78, 'never like this')]
READS = ['length', 'tempo', 'quiet', 'peak', 'shape']
# one color for each reading: cool is less than usual for the song, green is usual, warm is more. Before it has a usual, every color at once.
SCALE = [(0, (112, 48, 255)), (.18, (30, 110, 255)), (.36, (0, 196, 214)), (.5, (20, 214, 110)), (.64, (196, 222, 30)), (.82, (255, 138, 20)), (1, (255, 30, 110))]
NEW = ['#7030ff', '#00c4d6', '#14d66e', '#ff8a14', '#ff1e6e']
def color(t):
    i = max(k for k, (x, _) in enumerate(SCALE[:-1]) if t >= x); (x, a), (y, b) = SCALE[i], SCALE[i + 1]; return '#%02x%02x%02x' % tuple(round(m + (n - m) * (t - x) / (y - x)) for m, n in zip(a, b))
RAMP = [(24, 10, 60), (40, 40, 170), (0, 140, 200), (0, 200, 120), (200, 210, 40), (255, 140, 20), (255, 40, 60)]
clock = lambda s: f'{s // 60}:{s % 60:02d}'
nth = lambda n: f"{n}{'th' if 10 < n % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

class Own:
    """A reading's own normal: average and spread that forget by half every 30 nights."""
    def __init__(s): s.n = 0; s.w = s.m = s.v = 0.
    def score(s, x):
        r = None
        if s.n >= WARM:
            t = .5 * (1 + math.erf((x - s.m) / max(math.sqrt(s.v), 1e-6) / math.sqrt(2))); r = t
        k = .5 ** (1 / 30); s.w = s.w * k + 1; d = x - s.m; s.m += d / s.w; s.v = (1 - 1 / s.w) * (s.v + d * d / s.w); s.n += 1
        return r

def mood(x):
    return 'still learning what normal is' if x is None else [w for m, w in MOODS if x >= m][-1]

def remember(V, all_dates, long_date):
    own, avg, out, been, came, went, seen = {}, None, [], set(), {}, {}, []
    for i, v in enumerate(V):
        m, doc, d = v['measured'], v['documented'], v['date']; lv = m['levels']
        read = {'length': m['seconds'], 'tempo': m.get('bpm'), 'quiet': m['quietest_level'], 'peak': m['loudest_at'] / m['seconds'] * 100}
        if avg: read['shape'] = math.sqrt(sum((a - b) ** 2 for a, b in zip(lv, avg)) / len(lv))
        ts = {k: own.setdefault(k, Own()).score(r) for k, r in read.items() if r is not None}; ts = {k: t for k, t in ts.items() if t is not None}
        sc = [max(0, (abs(2 * t - 1) - .5) / .5) ** 1.5 for t in ts.values()]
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
        w = mood(u); mid = sum(ts.values()) / len(ts) if ts else 0; cs = {k: color(ts.get(k, mid)) for k in READS} if u is not None else dict(zip(READS, NEW)); seen.append((s, b)); been = now
        out.append({'n': i + 1, 'date': d, 'memory': say[:4], 'unusual': u, 'colors': cs, 'word': w, 'length': m['length'], **({'bpm': b} if b else {}), 'shape': m['shape'],
                    'levels': ''.join(str(min(9, (lv[j] + lv[j + 1]) // 20)) for j in range(0, len(lv), 2)), 'play_url': v['play_url'], 'stream_url': v['stream_url']})
    return out

def png(V):
    """The heat map: a row for each night, a column for each slice of the song. Written by hand so this needs no image library."""
    def col(x):
        x = min(1, max(0, (x / 100 - .2) / .75)) * 6; i = min(5, int(x)); return bytes(round(a + (b - a) * (x - i)) for a, b in zip(RAMP[i], RAMP[i + 1]))
    raw = b''.join(b'\0' + b''.join(map(col, v['measured']['levels'])) for v in V); w, h = len(V[0]['measured']['levels']), len(V)
    part = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(raw, 9)) + part(b'IEND', b'')

ORB_CSS = '''.ring{position:relative;max-width:460px;margin:0 auto;aspect-ratio:1;user-select:none;-webkit-user-select:none}.ring canvas{position:absolute;inset:0;width:100%;height:100%;border-radius:50%;touch-action:none;cursor:grab;-webkit-tap-highlight-color:transparent}.ring canvas:active{cursor:grabbing}
.ring.still::before{content:"";position:absolute;inset:12%;border-radius:50%;background:radial-gradient(circle at 30% 25%,#fff8,transparent 22%),conic-gradient(var(--o0,#7030ff),var(--o1,#00c4d6),var(--o2,#14d66e),var(--o3,#ff8a14),var(--o4,#ff1e6e),var(--o0,#7030ff))}
.ring div{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:#fff;pointer-events:none;text-shadow:0 1px 2px #000c,0 2px 14px #000b,0 0 30px #0008}.ring b{font:800 clamp(18px,5.4vw,25px)/1.2 var(--fd);max-width:54%;text-wrap:balance}.ring span{font-size:15px;font-weight:600;margin-top:4px}.ring em{font-style:normal;font-weight:700;font-size:16px;margin-top:6px}
'''
STYLE = '''<style>
@@CSS@@.doc #mem{min-height:8.6em;font-size:19px;line-height:1.5;text-align:center;margin:6px auto 0;max-width:30em;color:var(--ink)}#mem span{display:block}
.go{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:10px 0}.go button{padding:10px 16px;font-size:14px}.go .alt{background:var(--key);color:var(--ink);box-shadow:var(--key-sh)}.doc #live{text-align:center;min-height:1.6em;color:var(--c);font-weight:700;margin:0}
.map{position:relative;cursor:pointer;margin:8px 0 0 44px;height:540px}.map img{width:100%;height:100%;display:block;image-rendering:pixelated;border-radius:6px}.map i{position:absolute;left:-4px;right:-4px;height:4px;margin-top:-2px;background:#fff;box-shadow:0 0 0 1px #000;top:0}.map u{position:absolute;left:-44px;font-size:12px;line-height:1;color:var(--dim);text-decoration:none}
.keyc{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:14px;margin:10px 0}.keyc i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:6px;vertical-align:-1px}
</style>
'''
ORB = r'''// The orb: a small liquid solver after the owner's hopeful.vision and Planet Pulse. A finger pushes the gel; an elastic pull brings it back, and a round glass wall (W) keeps it inside.
// D is how far the gel at a point has been carried. Colors are drawn in the gel's own coordinates, so pushing never changes or muddies them.
const cv=$('cv'), gl=cv.getContext('webgl2',{premultipliedAlpha:true,alpha:true,antialias:false}), ptr=new Map();
if(gl&&(gl.getExtension('EXT_color_buffer_float')||gl.getExtension('EXT_color_buffer_half_float'))){
  const H='#version 300 es\nprecision highp float;precision highp sampler2D;in vec2 u;out vec4 o;uniform sampler2D A,B;uniform float dt;const float e=1./128.,W=.93;vec2 wall(vec2 v,vec2 p){float r=length(p);vec2 n=p/max(r,1e-4);v-=n*max(dot(v,n),0.)*smoothstep(W-.22,W,r);return v*(1.-smoothstep(W,W+.07,r));}\n', mk=f=>{const p=gl.createProgram();[[gl.VERTEX_SHADER,'#version 300 es\nlayout(location=0) in vec2 a;out vec2 u;void main(){u=a*.5+.5;gl_Position=vec4(a,0.,1.);}'],[gl.FRAGMENT_SHADER,H+f]].forEach(([t,s])=>{const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);gl.attachShader(p,h);});gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS)) throw Error('orb '+gl.getProgramInfoLog(p));return [p,new Proxy({},{get:(c,k)=>k in c?c[k]:c[k]=gl.getUniformLocation(p,k)})];};
  const push=mk(`uniform vec4 P[6];uniform float K[6];void main(){vec2 p=u*2.-1.,v=texture(A,u).xy;v=texture(A,u-v*dt*.5).xy;v+=texture(B,u).xy*13.*dt;v*=exp(-dt*2.1);
for(int i=0;i<6;i++){vec2 d=p-P[i].xy;float g=exp(-dot(d,d)*16.);v=mix(v,P[i].zw,g*min(1.,K[i]*dt));if(K[i]<0.) v+=d*g*-K[i];}v=wall(v,p);o=vec4(v/sqrt(1.+dot(v,v)*.03),0.,1.);}`),
  div=mk('void main(){o=vec4((texture(A,u+vec2(e,0)).x-texture(A,u-vec2(e,0)).x+texture(A,u+vec2(0,e)).y-texture(A,u-vec2(0,e)).y)*.5,0.,0.,1.);}'),
  prs=mk('void main(){o=vec4((texture(A,u+vec2(e,0)).x+texture(A,u-vec2(e,0)).x+texture(A,u+vec2(0,e)).x+texture(A,u-vec2(0,e)).x-texture(B,u).x)*.25,0.,0.,1.);}'),
  sub=mk('void main(){o=vec4(wall(texture(A,u).xy-.5*vec2(texture(B,u+vec2(e,0)).x-texture(B,u-vec2(e,0)).x,texture(B,u+vec2(0,e)).x-texture(B,u-vec2(0,e)).x),u*2.-1.),0.,1.);}'),
  map=mk('void main(){vec2 v=texture(B,u).xy*dt,k=u-v*.5,y=vec2(e*.5,0.),d=(mix(texture(A,k).xy,(texture(A,k+y).xy+texture(A,k-y).xy+texture(A,k+y.yx).xy+texture(A,k-y.yx).xy)*.25,min(.5,dt*9.))-v)*exp(-dt*.3);float l=length(d);o=vec4(d*(1.-dt*6.*smoothstep(.55,1.1,l)),0.,1.);}'),
  show2=mk(`uniform vec3 C[5];uniform float T,E,R;uniform float px;
vec2 warp(vec2 q,float z){vec2 s=q*(1.-.34*z);for(int i=1;i<6;i++){float f=float(i);s+=.4/f*sin(f*1.55*s.yx+vec2(T*.5+f*1.3,-T*.41+f*2.1));}return s;}
float hh(vec2 p){vec2 q=(p+texture(A,p*.5+.5).xy)/R;vec2 s=warp(q,sqrt(max(0.,1.-min(dot(q,q),1.))));return sin(s.x*3.1+T*.3)+sin(s.y*3.4-T*.26);}
void main(){vec2 p=u*2.-1.,D=texture(A,u).xy,q=(p+D)/R;float l=length(p+D*.62)/R,gw=1.+(length(p)-W)/R,bl=max(.2-abs(l-gw),0.)/.2;l=max(l,gw)+bl*bl*.05;float z=sqrt(max(0.,1.-min(l*l,1.)));
vec2 s=warp(q,z);vec3 c=vec3(0.);float W=0.;for(int i=0;i<5;i++){float a=float(i)*1.2566+T*.09;vec2 d=s-.72*vec2(cos(a),sin(a));float w=exp(-dot(d,d)*4.6)+.002;c+=C[i]*C[i]*w;W+=w;}c=sqrt(c/W);float m=sin(s.x*2.6-s.y*1.9+T*.35),k2=sin(s.y*3.1+s.x*1.4-T*.3);c=mix(c,c.brg,.24*smoothstep(.1,1.,m));c=mix(c,c.gbr,.18*smoothstep(.2,1.,k2));c=clamp(mix(vec3(dot(c,vec3(.3,.5,.2))),c,1.5),0.,1.);
float h=hh(p),e2=.02,rim=smoothstep(.12,.5,z);vec2 g=vec2(hh(p+vec2(e2,0))-h,hh(p+vec2(0,e2))-h)/e2*rim;g/=sqrt(1.+dot(g,g)*.012);vec3 n=normalize(vec3(p/R-g*.055,z+.12));
vec3 b=c*(.5+.42*z+.13*h*z)*(.85+.4*E);b+=c*pow(1.-z,2.2)*.75;b*=1.-.34*exp(-dot(p*vec2(1.,1.5),p*vec2(1.,1.5))*6.);
b+=rim*(pow(max(dot(n,normalize(vec3(-.45,.62,.64))),0.),42.)*.62+pow(max(dot(n,normalize(vec3(.5,-.6,.6))),0.),18.)*.1);
float in_=1.-smoothstep(1.-3.*px/R,1.,l),k=exp(-max(l-1.,0.)*7.)*(.34+.4*E)*(1.-smoothstep(.84,.99,length(p)));o=vec4(mix(c*k,min(b,vec3(1.)),in_),mix(k,1.,in_));}`);
  const tx=n=>{const t=gl.createTexture(),f=gl.createFramebuffer();gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA16F,n,n,0,gl.RGBA,gl.HALF_FLOAT,null);[[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]].forEach(([k,v])=>gl.texParameteri(gl.TEXTURE_2D,k,v));gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);return {t,f,n};};
  let V=[tx(128),tx(128)], Q=[tx(128),tx(128)], M=[tx(256),tx(256)], X=tx(128), T=5, was=0, seen=true, on=false, wake=0, now5=want.map(hex), res=2, slow=0;
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
  const run=([p,U],to,a,b,set)=>{gl.useProgram(p);gl.bindFramebuffer(gl.FRAMEBUFFER,to?to.f:null);const n=to?to.n:cv.width;gl.viewport(0,0,n,n);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,a.t);gl.uniform1i(U.A,0);if(b){gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,b.t);gl.uniform1i(U.B,1);}if(set) set(U);gl.drawArrays(gl.TRIANGLES,0,3);};
  const P=new Float32Array(24), K=new Float32Array(6);
  const step1=dt=>{P.fill(0);K.fill(0);let n=0;for(const [id,f] of ptr){if(n<6){const k=Math.min(1,dt*18);f.vx+=((f.x-f.lx)/dt-f.vx)*k;f.vy+=((f.y-f.ly)/dt-f.vy)*k;f.lx=f.x;f.ly=f.y;P.set([f.x,f.y,f.vx*1.15,f.vy*1.15],n*4);K[n++]=f.poke?-9*(f.hit||1):f.down||f.hover?24:0;f.poke=false;}if(!f.down&&!f.hover) ptr.delete(id);}
    run(push,V[1],V[0],M[0],U=>{gl.uniform1f(U.dt,dt);gl.uniform4fv(U.P,P);gl.uniform1fv(U.K,K);});V.reverse();run(div,X,V[0]);for(let i=0;i<14;i++){run(prs,Q[1],Q[0],X);Q.reverse();}run(sub,V[1],V[0],Q[0]);V.reverse();run(map,M[1],M[0],V[0],U=>gl.uniform1f(U.dt,dt));M.reverse();};
  const paint=()=>{const s=Math.min(900,Math.round(cv.clientWidth*Math.min(res,devicePixelRatio)));if(cv.width!==s) cv.width=cv.height=s;run(show2,null,M[0],null,U=>{gl.uniform3fv(U.C,now5.flat());gl.uniform1f(U.T,T);gl.uniform1f(U.E,level);gl.uniform1f(U.R,.76+.02*level);gl.uniform1f(U.px,2/s);});};
  const tick=t=>{const gap=t-was,dt=Math.min(.033,Math.max(.004,gap/1000));was=t;slow=gap>26?slow+1:Math.max(0,slow-1);if(slow>40&&res>.8) res*=.75,slow=0;if(!calm) T+=dt*flow*4;level+=(E-level)*Math.min(1,dt*4);now5=now5.map((c,i)=>{const w=hex(want[i]);return c.map((x,k)=>x+(w[k]-x)*Math.min(1,dt*3));});step1(dt);paint();
    if(seen&&(!calm||t<wake)) requestAnimationFrame(tick);else on=false;};
  const go=()=>{wake=performance.now()+4000;if(!on&&seen){on=true;requestAnimationFrame(t=>{was=t-16;tick(t);});}};draw=go;kick=n=>{for(let i=0;i<Math.min(5,1+n/2);i++){const a=Math.random()*6.3;ptr.set('k'+i,{x:.3*Math.cos(a),y:.3*Math.sin(a),lx:0,ly:0,vx:0,vy:0,poke:true,hit:.5+n/5});}go();};
  const at=(e,f)=>{const r=cv.getBoundingClientRect();f.x=(e.clientX-r.left)/r.width*2-1;f.y=1-(e.clientY-r.top)/r.height*2;const d=Math.hypot(f.x,f.y);if(d>.74){const k=(.74+.1*(1-Math.exp((.74-d)*5)))/d;f.x*=k;f.y*=k;}return f;};
  const fresh=(e,o)=>{const f=at(e,{vx:0,vy:0,...o});f.lx=f.x;f.ly=f.y;ptr.set(e.pointerId,f);go();};
  cv.onpointerdown=e=>{try{cv.setPointerCapture(e.pointerId);}catch(x){}fresh(e,{down:true,poke:true});};
  cv.onpointermove=e=>{const f=ptr.get(e.pointerId);if(f) at(e,f),go();else if(e.pointerType==='mouse') fresh(e,{hover:true});};
  cv.onpointerup=cv.onpointercancel=cv.onpointerleave=e=>{const f=ptr.get(e.pointerId);if(f) f.down=f.hover=false;};
  cv.addEventListener('webglcontextlost',()=>cv.parentNode.classList.add('still'));
  new IntersectionObserver(x=>{seen=x[0].isIntersecting;if(seen) go();}).observe(cv);
}else cv.parentNode.classList.add('still');
'''
# The orb is WebGL2 with half-float textures. No sin() hash noise in it: phones round that differently and draw a seam (it happened).
JS = r'''<script>
{const $=i=>document.getElementById(i), MON=['January','February','March','April','May','June','July','August','September','October','November','December'], calm=matchMedia('(prefers-reduced-motion: reduce)').matches;
let N, i=START, auto=0, E=.5, level=.5, want=FIRST, flow=.1, draw=()=>{}, kick=()=>{};
const hex=h=>[1,3,5].map(k=>parseInt(h.slice(k,k+2),16)/255), clk=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
const get=()=>N?Promise.resolve(N):fetch('/remembers.json').then(r=>r.json()).then(j=>N=j.nights);
const au=new Audio(); au.preload='none'; let heard=0,last=0,sent=false;
const stop=()=>{au.pause();au.removeAttribute('src');au.load();heard=last=0;sent=false;$('live').textContent='';$('hear').textContent='▶ HEAR THIS NIGHT';E=.5;};
const show=(k,keep)=>{i=Math.max(0,Math.min(N.length-1,k));const v=N[i],[y,m,d]=v.date.split('-');if(!keep&&au.getAttribute('src')) stop();
  $('when').textContent=`${MON[m-1]} ${+d}, ${y}`;$('num').textContent=`Night ${v.n} of ${N.length}`;$('word').textContent=v.word;want=READS.map(k=>v.colors[k]);flow=.1+(v.unusual||0)/220;want.forEach((c,k)=>$('ring').style.setProperty('--o'+k,c));$('five').querySelectorAll('i').forEach((x,k)=>x.style.background=want[k]);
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
@@ORB@@get().then(()=>{const h=N.findIndex(v=>v.date===location.hash.slice(1));show(h<0?i:h);}).catch(()=>{});}
</script>'''

def build(page, site, esc, long_date, slug):
    with open(f'shape/{slug(SONG)}.json', encoding='utf-8') as f: V = json.load(f)['versions']
    with open('songs.json') as f: S = json.load(f)
    N = remember(V, [S['d'][int(x, 36)] for x in S['s'][SONG].split(',')], long_date); v = N[0]; odd = sorted((x for x in N if x['unusual'] is not None), key=lambda x: -x['unusual'])[:5]
    data = {'song': SONG, 'what': 'One song meets the Grateful Dead once a night, in order, and knows only the nights behind it.', 'facts': 'Every fact is from tapes and setlists. The voice is imagined.',
            'unusual': '0 to 100: how far the night sits from the song’s own recent nights in length, tempo, quietest level, place of the peak and shape. Measured. Empty for the first nights, while it learns what normal is.',
            'colors': 'One for each reading. Violet and blue: less than usual for the song. Green: usual. Yellow, orange and pink: more. The first nights have every color, because there is no usual yet. They are measured, not a mood we claim for the band, the night or you.', 'question': 'Who were they?', 'page_url': site + PATH, 'license': 'https://creativecommons.org/licenses/by/4.0/', 'nights': N}
    with open('remembers.json', 'w', encoding='utf-8') as f: json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    with open('remembers.png', 'wb') as f: f.write(png(V))
    first = {}
    for k, x in enumerate(N): first.setdefault(x['date'][:4], k)
    marks = ''.join(f'<u style="top:{k / len(N) * 100:.1f}%">{y}</u>' for y, k in first.items() if y in ('1973', '1974', '1977', '1979', '1981', '1983', '1985', '1987', '1989', '1991', '1993', '1995'))
    body = ['<div class="crumbs"><a href="/">Home</a> › <a href="/shape/eyes-of-the-world">Eyes of the World</a> › Remembers</div>', f'<h1>{TITLE}</h1>',
        f'<p>You have heard the band play the song. This is the song meeting the band: {len(N)} nights, in order, and it only knows the ones behind it. <b>The voice is imagined. Every fact is real.</b></p>',
        f'<div class="ring" id="ring"><canvas id="cv" aria-hidden="true"></canvas><div><b id="when">{long_date(v["date"])}</b><span id="num">Night 1 of {len(N)}</span><em id="word">{v["word"]}</em></div></div>',
        f'<p id="mem">{"".join(f"<span>{esc(x)}</span>" for x in v["memory"])}</p><p id="live" role="status"></p>',
        '<div class="go"><button type="button" class="alt" id="prev">◀ Before</button><button type="button" id="hear">▶ HEAR THIS NIGHT</button><button type="button" class="alt" id="next">After ▶</button><button type="button" class="alt" id="all">Live through all of it</button></div>',
        '<h2>The orb</h2><p>Push it around. It is made of gel, and it always finds its way back. Its five colors are five things we measured that night, each against what was usual for the song just then. Cool colors mean less than usual, green means usual, and warm colors mean more. On its first nights it has every color, because it does not know what is usual yet.</p>',
        '<div class="keyc" id="five">' + ''.join(f'<span><i style="background:{c}"></i>{w}</span>' for c, w in zip(NEW, ['how long', 'how fast', 'how loud at its quietest', 'how late the peak', 'how different the shape'])) + '</div>',
        '<p>The word is all five together, from <b>familiar</b> to <b>never like this</b>. A stranger night flows faster. Play one and the orb glows with the loudness. The five colors are measured, the swirls between them are just light, and the mood is yours.</p>',
        '<p>The five strangest nights, by that measure:</p><ul id="odd">' + ''.join(f'<li><a href="/show/{x["date"]}" data-n="{x["n"]}">{long_date(x["date"])}</a> · {x["length"]}' + (f' · {x["bpm"]} beats a minute' if 'bpm' in x else '') + '</li>' for x in odd) + '</ul>',
        f'<h2>A whole life at once</h2><p>One row for each night and one color for each moment: blue is quiet, red is loud. You hear a life in order. An AI can hold all of it at the same time. Tap any row.</p><div class="map" id="map"><img src="/remembers.png" alt="Heat map of how loud each of {len(N)} nights was, from the start of the song to the end" width="120" height="{len(N)}"><i id="line"></i>{marks}</div>',
        '<h2>Who were they?</h2><p>That is the question the song is left with. It met the same people again and again, in different rooms, in different moods, as some left and others came. It never knew which night was the last. There is no right answer, and nothing to send us.</p>',
        f'<h2>For AI agents</h2><p>All {len(N)} memories are in one free file, in order: <a href="/remembers.json">{site}/remembers.json</a>. Each has the facts, the number, the color and the night’s shape on one line. This is <span id="gd">{long_date(v["date"])}</span>, from its first second to its last:</p><pre class="glyph" id="glyph">{v["shape"]}</pre><p><a id="full" href="/show/{v["date"]}">About this night</a> · <a href="/guess">Guess the next song</a> · <a href="/hey">Letters to AI models</a></p>',
        '<h2>How it works</h2><ul><li>For each night we compare five things with the song’s own recent past: its length, its tempo, its quietest level, where the peak falls and its overall shape. Older nights fade by half every 30 nights.</li><li>It measures difference, not quality. A strange number can also mean an odd tape.</li><li>Counts are nights on tape or in setlists, so the real number of times may be higher. Setlists come from <a href="https://github.com/jefmsmit/gdshowsdb">gdshowsdb</a>.</li></ul>',
        JS.replace('@@ORB@@', ORB).replace('START', '0', 1).replace('FIRST', json.dumps(NEW)).replace('READS.map', json.dumps(READS) + '.map').replace('SONGNAME', SONG), "<script>document.getElementById('odd').onclick=e=>{const a=e.target.closest('a');if(a){e.preventDefault();const m=document.getElementById('map'),r=m.getBoundingClientRect();m.dispatchEvent(new MouseEvent('click',{clientY:r.top+(a.dataset.n-.5)/" + str(len(N)) + "*r.height}));document.querySelector('.ring').scrollIntoView({block:'center'});}};document.getElementById('map').addEventListener('click',e=>{if(e.isTrusted) document.querySelector('.ring').scrollIntoView({block:'start'});});</script>"]
    from shape_pages import GLYPH
    ld = {'@context': 'https://schema.org', '@type': 'WebPage', 'name': TITLE, 'url': site + PATH, 'description': DESC, 'about': [{'@type': 'MusicGroup', 'name': 'Grateful Dead'}, {'@type': 'MusicComposition', 'name': SONG}], 'publisher': {'@type': 'Organization', 'name': 'NeonDeadhead', 'url': 'https://neondeadhead.com'}}
    with open('remembers.html', 'w', encoding='utf-8') as f: f.write(page(f'{TITLE}: Eyes of the World and the Grateful Dead', DESC, PATH, '\n'.join(body), ld, GLYPH + STYLE.replace('@@CSS@@', ORB_CSS)).replace('<main class="machine">', '<main class="machine doc">', 1))
