import {SITE,CORS} from './_lib.js';
// "This Day in Dead History": one night a day, as RSS (/feed.xml) and JSON Feed (/feed.json).
// The nights come from today/MM.json (build_today.py). The pick for a date never changes
// within a year, so a reader or a posting bot sees each entry once.
const DAYS=14, HOUR=10;                          // a new entry at 10:00 UTC, early morning in the US
const MONTHS=['January','February','March','April','May','June','July','August','September','October','November','December'];
const NAME='This Day in Dead History', ABOUT='A Grateful Dead show from this date, every day, free to play. By Dial-A-Dead.';
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const and=a=>a.length<2?a.join(''):a.slice(0,-1).join(', ')+' and '+a[a.length-1];
const nice=d=>`${MONTHS[+d.slice(5,7)-1]} ${+d.slice(8)}, ${d.slice(0,4)}`;

// Round anniversaries first (50 years, then 25 or 45), then soundboards with something
// to say, then a different one each year.
export function pickShow(list,year){
  const age=s=>year-s.d.slice(0,4), round=list.filter(s=>age(s)%10===0), five=list.filter(s=>age(s)%5===0);
  const pool=round.length?round:five.length?five:list, good=pool.filter(s=>s.sbd&&s.w&&s.songs.length), from=good.length?good:pool;
  return from[year%from.length];
}
export function entry(day,list){
  const s=pickShow(list,+day.slice(0,4)), years=day.slice(0,4)-s.d.slice(0,4), others=list.filter(x=>x!==s);
  const text=[`${years} years ago today, the Grateful Dead played${s.w?` ${s.w}:`:' on'} ${nice(s.d)}.`,
    s.long.length?`${s.long.length>1?'These are':'This is'} among the ten longest on tape: ${and(s.long)}.`:'',
    s.songs.length?`On the tape: ${and(s.songs)}.`:''].filter(Boolean).join(' ');
  return {id:`${SITE}/feed#${day}`,url:`${SITE}/show/${s.d}`,play:`${SITE}/?date=${s.d}`,date:s.d,where:s.w,
    title:`${years} years ago today: ${s.w?`${s.w}, `:''}${nice(s.d)}`,text,when:new Date(`${day}T${HOUR}:00:00Z`),
    others:others.map(x=>({date:x.d,where:x.w,url:`${SITE}/show/${x.d}`}))};
}
export async function entries(env,url,now=Date.now()){
  const days=[...Array(DAYS)].map((_,i)=>new Date(now-HOUR*36e5-i*864e5).toISOString().slice(0,10)), months={};
  await Promise.all([...new Set(days.map(d=>d.slice(5,7)))].map(async m=>{
    const r=await env.ASSETS.fetch(new URL(`/today/${m}.json`,url)); if(!r.ok) throw new Error(`today/${m} ${r.status}`); months[m]=await r.json();
  }));
  return days.filter(d=>months[d.slice(5,7)][d.slice(5)]).map(d=>entry(d,months[d.slice(5,7)][d.slice(5)]));   // no show on a few dates, such as Christmas
}
const html=e=>`<p>${esc(e.text)}</p><p><a href="${e.play}">Play the show</a> · <a href="${e.url}">About this night</a></p>`
  +(e.others.length?`<p>Also on this date: ${e.others.map(o=>`<a href="${o.url}">${o.date.slice(0,4)}${o.where?`, ${esc(o.where)}`:''}</a>`).join(' · ')}</p>`:'');
export const rss=list=>`<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<title>${NAME}</title><link>${SITE}/</link><description>${ABOUT}</description><language>en-us</language><ttl>240</ttl>
<atom:link href="${SITE}/feed.xml" rel="self" type="application/rss+xml"/>
<image><url>${SITE}/Skull.png</url><title>${NAME}</title><link>${SITE}/</link></image>
${list.map(e=>`<item><title>${esc(e.title)}</title><link>${e.url}</link><guid isPermaLink="false">${e.id}</guid><pubDate>${e.when.toUTCString()}</pubDate><description>${esc(html(e))}</description></item>`).join('\n')}
</channel></rss>`;
export const jsonFeed=list=>JSON.stringify({version:'https://jsonfeed.org/version/1.1',title:NAME,description:ABOUT,home_page_url:SITE+'/',feed_url:SITE+'/feed.json',
  icon:SITE+'/Skull.png',language:'en-US',authors:[{name:'NeonDeadhead',url:'https://neondeadhead.com'}],
  items:list.map(e=>({id:e.id,url:e.url,title:e.title,content_text:`${e.text} Play it: ${e.play}`,content_html:html(e),date_published:e.when.toISOString(),
    _dial_a_dead:{about:SITE+'/openapi.json',show_date:e.date,venue:e.where,play_url:e.play,also_on_this_date:e.others}}))});

export async function feed({request,env,waitUntil},type,make){
  const key=new Request(new URL(request.url).origin+new URL(request.url).pathname), hit=await caches.default.match(key);
  if(hit) return hit;
  try{
    const r=new Response(make(await entries(env,request.url)),{headers:{'Content-Type':`${type}; charset=utf-8`,'Cache-Control':'public, max-age=900',...CORS}});
    waitUntil(caches.default.put(key,r.clone()));
    return r;
  }catch(e){console.error('feed',e&&e.message);return new Response('The feed is unavailable right now.',{status:503,headers:{'Retry-After':'600',...CORS}});}
}
