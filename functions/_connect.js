// Dead Connections: how people, songs, venues, records and nights tie together.
// Reads the JSON build_connections.py writes beside each page. Used by the MCP
// dead_connections tool and by /api/connections.
import {SITE,norm} from './_lib.js';
import {talk} from './_eras.js';
import {get,NICK,searchHistory,essaysOn} from './_history.js';
let names=null, nights=null;
const key=s=>String(s||'').toLowerCase().replace(/['’.]/g,'').replace(/[^a-z0-9]+/g,' ').trim();
const loadNames=(env,url)=>names||=get(env,url,'/connections/find.json').then(a=>a.map(([title,path,kind])=>({title,path,kind,k:key(title)}))).catch(e=>{names=null;throw e;});
const loadNights=(env,url)=>nights||=get(env,url,'/connections/nights.json').catch(e=>{nights=null;throw e;});
const RANK=['song','person','venue','band','record','event','culture','film or book'];
const ref=x=>({title:x.title,kind:x.kind,url:SITE+x.path});
const dateOf=q=>{let m=q.match(/^(19\d\d)-(\d\d)-(\d\d)$/);if(m) return q;
  m=q.match(/^(\d{1,2})[/.-](\d{1,2})[/.-](?:19)?(\d\d)$/);return m?`19${m[3]}-${m[1].padStart(2,'0')}-${m[2].padStart(2,'0')}`:'';};

async function node(env,url,d,q){
  q=String(q||'').trim().slice(0,100);
  const all=await loadNames(env,url), day=dateOf(q);
  if(day){
    const s=d.shows[day]; if(!s) return null;
    const [room,topics]=(await loadNights(env,url))[day]||['',[]], by=new Map(all.map(x=>[x.path,x]));
    return {title:`${day}, ${[s.venue,s.city].filter(Boolean).join(', ')}`,kind:'night',url:`${SITE}/show/${day}`,nights:[day],nights_are:'on tape',named:[],
      related:[room,...topics].map(p=>by.get(p)).filter(Boolean).map(ref),songs:(d.byDate.get(day)||[]).map(t=>({title:t})),essays:await essaysOn(env,url,day),other:[]};
  }
  const k=key(q).replace(/^the (?=.)/,''), nick=k==='dead'?'grateful dead':NICK[k]&&key(NICK[k].replace(/ \(.*/,'')); if(!k) return null;
  const strip=s=>s.replace(/^the /,''), sng=norm(q), w=k.split(' ');
  const hit=all.map(x=>{const t=strip(x.k);
    const s=nick&&x.k===nick?6:t===k?5:x.kind==='song'&&norm(x.title)===sng?5:x.kind==='venue'&&strip(key(x.title.split(', ')[0]))===k?5:t.startsWith(k+' ')?(x.kind==='venue'?4:3):w.every(y=>(' '+t+' ').includes(' '+y+' '))?2:0;
    return {x,s};}).filter(h=>h.s).sort((a,b)=>b.s-a.s||(a.s>4?RANK.indexOf(a.x.kind)-RANK.indexOf(b.x.kind):0)||a.x.k.length-b.x.k.length);
  let path=hit[0]&&hit[0].x.path;
  if(!path){const f=(await searchHistory(env,url,q))[0];if(f&&f.page) path=f.page.slice(SITE.length);}   // "the guy who built the speakers"
  if(!path) return null;
  if(path.startsWith('/show/')) return node(env,url,d,path.slice(6));                                  // a room with one night
  const n=await get(env,url,path+'.json'), t=talk(q.toLowerCase().replace(/[’`]/g,"'"));
  if(n.nights_are==='named in its story'&&t.ranges.length===1&&!t.rest.trim()){                       // "Europe 72" is a tour as well as a record
    const [from,to]=t.ranges[0]; n.story_nights=n.nights; n.nights=d.dates.filter(x=>x>=from&&x<=to); n.nights_are='on tape from that time';
  }
  return {title:n.title,kind:n.kind,url:SITE+n.page,...(n.about?{about:n.about,source:n.source}:{}),nights:n.nights,nights_are:n.nights_are,named:n.story_nights||[],
    related:n.related.map(([title,path,kind])=>ref({title,path,kind})),songs:n.songs.map(([title,p])=>({title,url:SITE+p})),essays:n.essays,other:hit.slice(1,5).map(h=>ref(h.x))};
}
const slim=({nights,named,other,...n})=>({...n,nights_total:nights.length});

/** One thing and what it touches, or what two things share. brief() turns a date into a show. */
export async function connect(env,url,d,topic,to,limit,brief){
  const a=await node(env,url,d,topic); if(!a) return {missing:topic};
  if(!to) return {...slim(a),nights:(a.named.length?a.named:a.nights).slice(0,limit).map(brief),...(a.named.length?{nights_shown:'the nights its story names'}:{}),...(a.other.length?{other_matches:a.other}:{})};
  const b=await node(env,url,d,to); if(!b) return {missing:to};
  const has=new Set(b.nights), shared=a.nights.filter(x=>has.has(x)), near=new Set(b.related.map(r=>r.url));
  return {from:slim(a),to:slim(b),linked:a.related.some(r=>r.url===b.url)||b.related.some(r=>r.url===a.url),
    shared_nights_total:shared.length,shared_nights:shared.slice(0,limit).map(brief),shared_topics:a.related.filter(r=>near.has(r.url))};
}
