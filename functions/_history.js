// Search over history/ (built by build_history.py): Wikipedia articles about
// the Grateful Dead (CC BY-SA), and titles of essays elsewhere to link to. The small index is parsed once; article files load on demand.
let idx=null;
export const get=async(env,url,p)=>{const r=await env.ASSETS.fetch(new URL(p,url));if(!r.ok) throw new Error(p+' '+r.status);return r.json();};
const STOP=new Set('a an and are as at be by did do does for from had has have how in into is it its me of on or s so tell that the their them they this to us was were what when where which who whom why with about grateful dead band history story explain happened get got come came many much there tell more'.split(' '));
const stem=w=>w.length>4?w.replace(/(?:ing|ed|es|s)$/,''):w;
export const words=s=>[...new Set(String(s||'').toLowerCase().replace(/[’']/g,'').split(/[^a-z0-9]+/).filter(w=>w&&!STOP.has(w)).map(stem))];
// The index holds each field's words ready-split (" wall sound "), see words() in build_history.py.
const has=(s,w)=>s.includes(' '+w+' ');
const ALSO={die:['died','death'],leave:['left','departure'],born:['birth'],name:['named','warlock']};
export const NICK={pigpen:'Ron "Pigpen" McKernan',bear:'Owsley Stanley',owsley:'Owsley Stanley',jerry:'Jerry Garcia',garcia:'Jerry Garcia',bobby:'Bob Weir',weir:'Bob Weir',phil:'Phil Lesh',lesh:'Phil Lesh',kreutzmann:'Bill Kreutzmann',mickey:'Mickey Hart',brent:'Brent Mydland',vince:'Vince Welnick',winterland:'Winterland Ballroom',tape:'Deadhead',taper:'Deadhead',tap:'Deadhead',trad:'Deadhead',trade:'Deadhead',trader:'Deadhead'};
export async function searchHistory(env,url,q,topic){
  idx||=get(env,url,'/history/index.json').catch(e=>{idx=null;throw e;});
  const all=await idx, qs=words(q), whole=/^(?:the )?(?:grateful dead|band)$/i.test(String(q).trim())||!qs.length;
  if(whole) qs.push('formation');
  const idf=Object.fromEntries(qs.map(w=>[w,Math.log(1+all.length/(1+all.filter(e=>has(e.t,w)||has(e.h,w)||has(e.i,w)||has(e.b,w)).length))]));
  // A nickname counts only when it is the whole subject: "Who was Pigpen?", not "Jerry Garcia Band".
  const subj=qs.filter(w=>!ALSO[w]), nick=subj.length?(subj.every(w=>NICK[w]===NICK[subj[0]])?NICK[subj[0]]:''):'Grateful Dead';
  const same=s=>String(s||'').toLowerCase().replace(/\(.*?\)/g,'').replace(/[^a-z0-9]/g,'');
  const hits=all.map(e=>{
    let s=0, n=0; for(const w of qs){if(has(e.t,w)) n++;s+=idf[w]*((has(e.h,w)?1.5:0)+(has(e.i,w)?1.5:0)+(has(e.b,w)?2:0));}
    // A title named in full ("What guitars did JERRY GARCIA play?") is what the question is about.
    if(n){const part=Math.min(1,n/e.len);s+=qs.reduce((x,w)=>x+(has(e.t,w)?idf[w]:0),0)*5*part;if(part===1) s+=6*n;}
    if(same(e.title)===same(topic||q)) s+=60;
    if(nick===e.title) s+=20;
    if(e.title==='Grateful Dead') s+=whole?50:qs.some(w=>all.some(x=>has(x.t,w)))?0:4;       // the general article catches what nothing else covers
    return {e,s};
  }).filter(h=>h.s>0).sort((a,b)=>b.s-a.s).slice(0,3);
  // Word tests by regex: splitting whole articles into words costs too much CPU.
  const rx=qs.map(w=>new RegExp(`\\b(?:${[w,...(ALSO[w]||[])].join('|')})(?:ing|ed|es|s)?\\b`,'i'));
  return (await Promise.all(hits.filter(h=>h.s>=hits[0].s*.35).map(async({e},n)=>{
    const a=await get(env,url,`/history/${e.id}.json`), max=n?900:3200;
    // Whole paragraphs, in reading order: the opening plus those that match best.
    let head=''; const ps=[];
    for(const l of a.text.split('\n')){const m=l.match(/^== (.+) ==$/);if(m) head=m[1];else if(l) ps.push({l,head,k:ps.length});}
    ps.forEach(p=>{p.s=qs.reduce((s,w,i)=>s+(rx[i].test(p.l)||rx[i].test(p.head)?idf[w]:0)+(ALSO[w]&&rx[i].test(p.head)?idf[w]*2:0),0);p.hit=p.s>0;
      if(p.l.length<90) p.s*=.3;if(!p.k) p.s+=99;});             // track lists and credits rank last
    if(!whole&&!ps.some(p=>p.hit)) return null;
    const keep=[]; let left=max;
    for(const p of [...ps].sort((x,y)=>y.s-x.s||x.k-y.k)){if(p.l.length>left){if(!keep.length) keep.push({...p,l:p.l.slice(0,left)+'…'});continue;}keep.push(p);left-=p.l.length;if(left<200) break;}
    keep.sort((x,y)=>x.k-y.k); let last='';
    const text=keep.map(p=>{const h=p.head&&p.head!==last?`[${p.head}] `:'';last=p.head;return h+p.l;}).join('\n');
    return {title:a.title,...(e.p?{page:'https://dialadead.com'+e.p}:{}),text,source:a.source,url:a.url,license:a.license,excerpt:text.length<a.text.length};
  }))).filter(Boolean);
}
// Copyrighted sites: linked, never copied. links.json has titles and addresses only.
let lk=null;
export const links=(env,url)=>lk||=get(env,url,'/history/links.json').catch(e=>{lk=null;throw e;});
const pub=l=>({title:l.title,url:l.url,site:l.site});
export const essaysOn=async(env,url,date)=>(await links(env,url)).filter(l=>l.dates.includes(date)).slice(0,4).map(pub);
export async function essaysAbout(env,url,q){
  const qs=words(q); if(!qs.length) return [];
  return (await links(env,url)).map(l=>({l,s:qs.filter(w=>has(l.t,w)).length/qs.length})).filter(x=>x.s>=.6).sort((a,b)=>b.s-a.s||a.l.t.length-b.l.t.length).slice(0,5).map(x=>pub(x.l));
}
export const READING=[
  {name:'The Annotated Grateful Dead Lyrics',about:'references behind the songs',url:'https://artsites.ucsc.edu/GDead/agdl/'},
  {name:'Grateful Dead Guide (Dead Essays)',about:'deep essays on shows, songs and eras',url:'https://deadessays.blogspot.com/'},
  {name:'Lost Live Dead',about:'research on early and obscure shows',url:'https://lostlivedead.blogspot.com/'},
  {name:'Grateful Dead Family Discography',about:'every record and song version',url:'https://www.deaddisc.com/'},
  {name:'Grateful Dead Wiki',about:'fan wiki',url:'https://gratefuldead.fandom.com/'},
  {name:'Dead.net',about:'the official site',url:'https://www.dead.net/'},
  {name:'Grateful Dead Archive Online',about:'UC Santa Cruz archive of posters, photos and letters',url:'https://www.gdao.org/'}];
