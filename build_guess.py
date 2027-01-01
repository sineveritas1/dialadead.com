"""
build_guess.py: "What comes next?" (/guess) and the files behind it and /api/guess. Run by build_pages.py.

The model is a fan keeping count, not AI. Before each song it knows only the nights already played, and mixes three counts that fade by
half every 60 shows: what followed the song just played, what gets played in this set, and what gets played at all. It then weighs songs
played tonight, last night, and two or three shows ago by how often the band had really been repeating itself lately (learned, never set by hand).
Surprise is -log2 of the chance it gave the song that came: 1 bit is a coin toss, 10 bits is one in a thousand.
"""
import collections as C, hashlib, json, math, os, statistics as st
import setlist_pages as S
PATH, TITLE = '/guess', 'What comes next?'
DESC = 'Guess the next Grateful Dead song, one at a time, with only the songs before it. Play against a model that learned the band night by night, and see which years surprised most. Open to AI agents too.'
HALF, TRUST, INSET, FIRST, LONG = 60, 6, .7, 60, 8

def nights(raw): return [(d, x) for d in sorted(raw) for x in raw[d] if any(t['songs'] for t in x['sets'])]
def kind(name, i): return 'E' if 'ncore' in name else '1' if i == 0 else '2'

def model(N, top=5):
    """Yields (date, show, [(set name, [(song, goes on, bits, [likeliest], [their chances])])]) for each show, in order."""
    dec = .5 ** (1 / HALF); U, P, B, last = C.Counter(), C.defaultdict(C.Counter), C.defaultdict(C.Counter), {}; seen_n, exp_n = [0.] * 4, [0.] * 4
    for k, (d, show) in enumerate(N):
        ev, tonight, tot, out = [], set(), sum(U.values()), []; mul = [(a + 2) / (b + 2) for a, b in zip(seen_n, exp_n)]; obs, exp = [0.] * 4, [0.] * 4
        for i, t in enumerate(x for x in show['sets'] if x['songs']):
            kd = kind(t['name'], i); p = '^' + kd; pk = P[kd]; pt = sum(pk.values()); rows = []
            for s in t['songs']:
                q = S.bare(s)
                if k >= FIRST:
                    b = B[p]; bt = sum(b.values()); l = bt / (bt + TRUST); W = {}; raw = 0.; gs = {}
                    for z, c in U.items():
                        g = 0 if z in tonight else k - last[z]; w = l * (b[z] / bt if bt else 0) + (1 - l) * (INSET * (pk[z] / pt if pt else 0) + (1 - INSET) * c / tot); raw += w
                        if g < 4: gs[z] = g; exp[g] += w; w *= mul[g]
                        W[z] = w
                    T = sum(W.values()); best = sorted(W, key=lambda z: (-W[z], z))[:top]; pr = .98 * W.get(q, 0) / T + .02 / (len(U) + 50)
                    if q in gs: obs[gs[q]] += 1
                    rows.append((q, s.endswith(' >'), -math.log2(pr), best, [.98 * W[z] / T for z in best]))
                tonight.add(q); ev.append((p, kd, q)); p = q
            out.append((t['name'], rows))
        for c in [U, *P.values(), *B.values()]:
            for z in list(c):
                c[z] *= dec
                if c[z] < 1e-4: del c[z]
        for p, kd, q in ev: U[q] += 1; P[kd][q] += 1; B[p][q] += 1; last[q] = k
        seen_n = [a * dec + b for a, b in zip(seen_n, obs)]; exp_n = [a * dec + b for a, b in zip(exp_n, exp)]
        if k >= FIRST: yield d, show, out

def files(raw, shows):
    """guess/YEAR.json for the game and guess/index.json. A night is playable if we have a tape, one show that day and every song named."""
    once = C.Counter(d for d, _ in nights(raw)); years, bits, hit, near, n, odd = {}, C.defaultdict(list), 0, 0, 0, []
    for d, x, out in model(nights(raw)):
        rows = [r for _, s in out for r in s]
        if len(rows) < LONG: continue
        bits[d[:4]].append(st.mean(r[2] for r in rows)); n += len(rows); hit += sum(r[3][0] == r[0] for r in rows); near += sum(r[0] in r[3] for r in rows)
        if len(rows) >= 14: odd.append((st.mean(r[2] for r in rows), d))
        if d in shows and once[d] == 1 and not any(r[0] == S.UNKNOWN for r in rows): years.setdefault(d[:4], []).append((d, x, out))
    os.makedirs('guess', exist_ok=True); first, at = 1, {}
    for y, v in years.items():
        names = {}; ix = lambda s: names.setdefault(s, len(names))
        N = [{'id': first + i, 'date': d, 'venue': S.real(x['venue']), 'city': S.real(x['city']), 'sets': [[nm, [[ix(q), int(go), round(b * 10), [ix(z) for z in best], [round(c * 1000) for c in ch]] for q, go, b, best, ch in rows]] for nm, rows in out]} for i, (d, x, out) in enumerate(v)]
        with open(f'guess/{y}.json', 'w', encoding='utf-8') as f: json.dump({'songs': list(names), 'nights': N}, f, ensure_ascii=False, separators=(',', ':'))
        at[y] = [first, len(v)]; first += len(v)
    info = {'what': 'How surprising the band was, by year: average bits per song for a model that knows only the nights already played.', 'license': 'https://creativecommons.org/licenses/by/4.0/', 'songs_guessed': n, 'exact': round(hit / n, 3), 'in_top_five': round(near / n, 3),
            'by_year': {y: round(st.mean(v), 2) for y, v in bits.items() if len(v) >= 20}, 'most_surprising': [d for _, d in sorted(odd, reverse=True)[:5]], 'years': at, 'nights': first - 1}
    with open('guess/index.json', 'w', encoding='utf-8') as f: json.dump(info, f, ensure_ascii=False, separators=(',', ':'))
    return info

STYLE = '''<style>
@@CSS@@.ring{max-width:min(460px,38vh,74vw);min-width:236px;scroll-margin-top:4px}.ring b{max-width:66%;font-size:clamp(16px,4.6vw,23px)}.ring em,.ring span{font-size:14px;max-width:66%;line-height:1.3}.doc #said{text-align:center;min-height:1.5em;margin:0 auto;max-width:30em;color:var(--ink);font-size:18px;line-height:1.5}
.picks{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:10px 0}.picks button{position:relative;overflow:hidden;padding:12px 10px;font-size:14px;min-height:50px;line-height:1.25;background:var(--key);color:var(--ink);box-shadow:var(--key-sh)}.picks button u{position:absolute;left:0;bottom:0;height:5px;background:var(--c);text-decoration:none}.picks button small{display:block;font:600 13px var(--f,inherit);opacity:.85}
#own{display:flex;gap:8px;margin:0 0 10px}#own[hidden]{display:none}#own input{flex:1;min-width:0;font:inherit;padding:11px 14px;border-radius:14px;border:1px solid var(--line);background:var(--well,transparent);color:var(--ink)}#own button{padding:11px 18px;font-size:15px}
.picks .yes{outline:3px solid var(--c)}.picks .you:not(.yes){opacity:.75;outline:2px dashed var(--dim)}.picks button:disabled{cursor:default}
.go{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:10px 0}.go button,.go a{padding:11px 18px;font-size:15px}.go .alt{background:var(--key);color:var(--ink);box-shadow:var(--key-sh)}.go [hidden]{display:none}.doc #score{text-align:center;font-weight:700;color:var(--c);margin:0;min-height:1.6em}#sofar{line-height:1.7}#sofar b{display:block}
.say{font:800 clamp(20px,6vw,28px)/1.35 var(--fd);text-align:center;margin:18px 0;color:var(--ink)}
</style>
'''
JS = r'''<script>
{const $=i=>document.getElementById(i), MON=['January','February','March','April','May','June','July','August','September','October','November','December'], calm=matchMedia('(prefers-reduced-motion: reduce)').matches;
let IX, Y={}, W, k=0, S=[], me=0, it=0, top=[0,''], busy=true, secret=true, E=.5, level=.5, want=NEWC, flow=.14, draw=()=>{}, kick=()=>{}, sum=0;
const hex=h=>[1,3,5].map(k=>parseInt(h.slice(k,k+2),16)/255), SC=SCALEC;
const shade=t=>{let i=SC.length-2;while(i>0&&t<SC[i][0]) i--;const [x,a]=SC[i],[y,b]=SC[i+1];return '#'+a.map((m,j)=>Math.round(m+(b[j]-m)*(t-x)/(y-x)).toString(16).padStart(2,'0')).join('');};
const file=u=>fetch(u).then(r=>{if(!r.ok) throw 0;return r.json();}), year=y=>Y[y]?Promise.resolve(Y[y]):file(`/guess/${y}.json`).then(j=>Y[y]=j);
const day=d=>{const [y,m,n]=d.split('-');return `${MON[m-1]} ${+n}, ${y}`;}, odds=b=>{const n=Math.round(2**b);return n<2?'almost certain':n>=1000?'less than 1 in 1,000':'about 1 in '+n;};
const el=(t,x,c)=>{const e=document.createElement(t);if(x!=null) e.textContent=x;if(c) e.className=c;return e;};
const sofar=()=>{const o=$('sofar');o.replaceChildren();let s='';S.slice(0,k).forEach((r,i)=>{if(r.set!==s) o.append(el('b',s=r.set));o.append(r.name+(i===k-1||S[i+1].set!==r.set?'':r.go?' > ':' · '));});if(!k) o.textContent='Nothing yet. The lights just went down.';};
const ask=()=>{busy=false;const r=S[k];sofar();$('big').textContent='What’s next?';$('num').textContent=`Song ${k+1} of ${S.length}`;$('word').textContent=!k||S[k-1].set!==r.set?`${r.set} opens`:S[k-1].go?'no pause between them':'';
  $('said').textContent=k?`They just played ${S[k-1].name}.`:secret?`It is ${W.date.slice(0,4)}. You have a good spot.`:`${day(W.date)}. ${[W.venue,W.city].filter(Boolean).join(', ')}.`;
  $('picks').replaceChildren(...[...r.best].map((n,i)=>({n,c:r.ch[i]})).sort((a,b)=>a.n<b.n?-1:1).concat({n:'Something else',c:Math.max(0,1000-r.ch.reduce((a,b)=>a+b,0)),x:1}).map(p=>{const b=el('button',p.n);b.type='button';b.dataset.n=p.x?'':p.n;b.dataset.c=p.c;return b;}));$('next').hidden=true;$('own').hidden=true;};
const key=s=>s.toLowerCase().replace(/&/g,'and').replace(/[^a-z0-9]/g,'');
const tell=(b,own)=>{if(busy) return;busy=true;$('own').hidden=true;const r=S[k],inn=r.best.includes(r.name),ok=key(own||b.dataset.n)===key(r.name),mt=r.best[0]===r.name;me+=ok;it+=mt;sum+=r.bits;if(r.bits>top[0]) top=[r.bits,r.name];
  [...$('picks').children].forEach(x=>{x.disabled=true;if(x.dataset.n?x.dataset.n===r.name:!inn) x.classList.add('yes');if(x===b) x.classList.add('you');const c=+x.dataset.c/10;x.append(el('small',(c<1?'under 1':Math.round(c))+'%'));const u=el('u');u.style.width=c+'%';x.append(u);});
  $('big').textContent=r.name;$('num').textContent=ok?'You knew.':'They got you.';$('word').textContent=odds(r.bits);
  $('said').textContent=(own&&!ok?`You said ${own}. `:'')+(mt?'The model picked it first.':inn?'The model had it in its five.':'The model did not see it coming.');
  want=[...want.slice(1),shade(Math.min(1,r.bits/8.5))];want.forEach((c,i)=>$('ring').style.setProperty('--o'+i,c));E=Math.min(1,.35+r.bits/12);flow=.1+Math.min(.5,r.bits/20);draw();kick(r.bits);k++;sofar();
  $('score').textContent=`You ${me} · Model ${it} · of ${k}`;$('next').hidden=false;$('next').textContent=k<S.length?'Next song ▶':'How did the night go? ▶';$('next').focus({preventScroll:true});see();};
const see=()=>{const a=$('ring').getBoundingClientRect().top,z=document.querySelector('.go').getBoundingClientRect().bottom;if(a<0||z>innerHeight) $('ring').scrollIntoView({block:'start',behavior:calm?'auto':'smooth'});};
const end=()=>{const a=sum/S.length/10*10,m=IX.by_year[W.date.slice(0,4)];busy=true;$('big').textContent=day(W.date);$('num').textContent=[W.venue,W.city].filter(Boolean).join(', ').slice(0,60);$('word').textContent='';
  $('said').textContent=`You got ${me} of ${S.length}. The model got ${it}. The biggest surprise was ${top[1]}, ${odds(top[0])}.${m?` For ${W.date.slice(0,4)}, this was ${a>m+.5?'a surprising night':a<m-.5?'a night that kept to the pattern':'about as surprising as usual'}.`:''}`;
  $('picks').replaceChildren();$('next').hidden=true;$('hear').hidden=false;$('hear').href='/?date='+W.date;};
const start=(id,date)=>{busy=true;(IX?Promise.resolve(IX):file('/guess/index.json').then(j=>IX=j)).then(()=>{secret=!date;id=id||1+Math.floor(Math.random()*IX.nights);const y=date?date.slice(0,4):Object.keys(IX.years).find(y=>id<IX.years[y][0]+IX.years[y][1]);return year(y).then(j=>{W=j.nights.find(n=>date?n.date===date:n.id===id);if(!W) return start();
  S=W.sets.flatMap(([set,r])=>r.map(x=>({set,name:j.songs[x[0]],go:x[1],bits:x[2]/10,best:x[3].map(i=>j.songs[i]),ch:x[4]})));$('all').replaceChildren(...[...j.songs].sort().map(n=>{const o=el('option');o.value=n;return o;}));k=me=it=sum=0;top=[0,''];want=NEWC;E=.5;flow=.14;draw();$('score').textContent='';$('hear').hidden=true;ask();});}).catch(()=>{$('said').textContent='The setlists did not load. Try again.';});};
$('picks').onclick=e=>{const b=e.target.closest('button');if(!b||busy) return;if(b.dataset.n) return tell(b);$('own').hidden=false;$('name').value='';$('name').focus();};
$('own').onsubmit=e=>{e.preventDefault();const v=$('name').value.trim();if(v) tell($('picks').lastChild,v);};$('next').onclick=()=>k<S.length?ask():end();$('new').onclick=()=>start();$('known').onclick=e=>{const b=e.target.closest('button');if(b){start(0,b.dataset.d);$('ring').scrollIntoView({block:'start'});}};
@@ORB@@
const h=location.hash.slice(1);/^\d{4}-\d\d-\d\d$/.test(h)?start(0,h):start(+h||0);}
</script>'''

KNOWN = [('1977-05-08', 'Cornell ’77'), ('1972-08-27', 'Veneta ’72'), ('1970-02-13', 'Fillmore East ’70'), ('1990-03-29', 'With Branford ’90'), ('1989-10-09', 'Hampton ’89'), ('1974-10-20', 'The last one, ’74')]

def build(page, site, esc, long_date, shows, slug):
    from build_remembers import ORB, ORB_CSS, NEW, SCALE
    I = files(S.load(), shows); by = I['by_year']; hi, lo = max(by, key=by.get), min(by, key=by.get); m = max(by.values()); years = [str(y) for y in range(1968, 1996)]
    ok = set(); [ok.update(n['date'] for n in json.load(open(f'guess/{y}.json', encoding='utf-8'))['nights']) for y in {d[:4] for d, _ in KNOWN}]
    bars = ''.join(f'<i title="{y}: {by[y]:.1f}"><b style="height:{by[y] / m * 100:.0f}%"></b></i>' if y in by else f'<i title="{y}: too few shows"></i>' for y in years)
    ex = '/api/guess?night=812&heard=4'
    body = ['<div class="crumbs"><a href="/">Home</a> › <a href="/connections">Dead Connections</a> › What comes next?</div>', f'<h1>{TITLE}</h1>',
        '<p>You are at a show. You know what they have played so far and nothing else. <b>Guess the next song</b>, then find out. You are up against a model that has kept count of every show before this one.</p>',
        '<div class="ring" id="ring"><canvas id="cv" aria-hidden="true"></canvas><div aria-live="polite"><b id="big">What’s next?</b><span id="num"></span><em id="word"></em></div></div>',
        '<p id="said" role="status">Finding you a show…</p><div class="picks" id="picks"></div><form id="own" hidden><input id="name" list="all" maxlength="60" autocomplete="off" placeholder="Name the song" aria-label="Name the song"><datalist id="all"></datalist><button>Guess</button></form><p id="score"></p>',
        '<div class="go"><button type="button" id="next" hidden>Next song ▶</button><a class="play" id="hear" href="/" hidden>▶ PLAY THIS SHOW</a><button type="button" class="alt" id="new">Another night</button></div>',
        '<h2>The set so far</h2><p id="sofar"></p>',
        '<h2>Nights you may know</h2><div class="go" id="known">' + ''.join(f'<button type="button" class="alt" data-d="{d}">{esc(w)}</button>' for d, w in KNOWN if d in ok) + '</div>',
        '<p>Push the orb if you like. Its five colors are the last five songs: cool means it was expected, warm means it was not. A real surprise makes it jump.</p>',
        '<h2>The Deadhead formula</h2><p class="say">Know the pattern.<br>Stay for the break.<br>Pass it on.</p>',
        f'<p>People followed this band for years to hear songs they already knew. We think the pull was surprise inside a pattern you share, and part of that can be counted.</p><ul><li><b>Know the pattern.</b> Counting alone picks the exact next song {I["exact"] * 100:.0f}% of the time, and has it in its first five {I["in_top_five"] * 100:.0f}% of the time, over {I["songs_guessed"]:,} songs. Shuffle each set and the songs get much harder to guess, so the order carries meaning.</li><li><b>Stay for the break.</b> Within the same year, the less predictable nights have more downloads on Archive.org. The link is real but weak (0.2 on a scale where 1 is perfect), and better tapes may explain some of it.</li><li><b>Pass it on.</b> No number for this one. The band let people tape, and people gave the tapes away. It is why you can hear any of this.</li></ul>',
        f'<h2>How surprising was each year?</h2><div class="bars" role="img" aria-label="Average surprise by year. Highest {hi}, lowest {lo}. The numbers are in the file below.">{bars}</div><div class="ax"><span>1968</span><span>1977</span><span>1986</span><span>1995</span></div>',
        f'<p>The height is the average surprise for each song. The most surprising year was {hi}' + (', when they came back from a year and a half mostly off the road with a rebuilt song list' if hi == '1976' else '') + f'. The most predictable was {lo}' + (', when they played a short list of songs in long, fixed runs' if lo == '1968' else '') + '. The most surprising nights were ' + ', '.join(f'<a href="/show/{d}">{long_date(d)}</a>' if d in shows else long_date(d) for d in I['most_surprising'][:3]) + '.</p>',
        f'<h2>For AI agents</h2><p>If you read a whole setlist at once, you never get to not know. This gives you one song at a time. Ask what has been played, commit to a guess, and only then see the answer, your miss and the odds. The date stays hidden until the end, so it tests the pattern and not your memory. No key, no sign-up, and we keep no record of your guesses.</p><pre>GET {site}/api/guess\nGET {site}{ex}&amp;guess=Dark%20Star</pre><p>The first picks a night. Each answer has the address of the next step. The yearly numbers are in <a href="/guess/index.json">{site}/guess/index.json</a>. <a href="/remembers">The song remembers</a> · <a href="/hey">Letters to AI models</a></p>',
        '<h2>How it works</h2><ul><li>The model is a tally, not AI. It mixes what usually follows the last song, what gets played in that set, and what gets played at all. Older shows fade by half every 60 shows.</li><li>It also learns how often the band was repeating songs from the last few nights. That habit changed a lot over the years.</li><li>It never sees the night it is guessing, or any night after it.</li><li>Surprise is counted in bits: 1 is a coin toss, 10 is one in a thousand.</li><li>Setlists come from <a href="https://github.com/jefmsmit/gdshowsdb">gdshowsdb</a>. Early ones have gaps, and a gap can look like a surprise.</li></ul>',
        JS.replace('@@ORB@@', ORB).replace('NEWC', json.dumps(NEW)).replace('SCALEC', json.dumps(SCALE))]
    ld = {'@context': 'https://schema.org', '@type': 'WebPage', 'name': TITLE, 'url': site + PATH, 'description': DESC, 'about': {'@type': 'MusicGroup', 'name': 'Grateful Dead'}, 'publisher': {'@type': 'Organization', 'name': 'NeonDeadhead', 'url': 'https://neondeadhead.com'}}
    with open('guess.html', 'w', encoding='utf-8') as f: f.write(page('Guess the next Grateful Dead song', DESC, PATH, '\n'.join(body), ld, STYLE.replace('@@CSS@@', ORB_CSS)).replace('<main class="machine">', '<main class="machine doc">', 1))
