import {canonSong,rawKey} from './_names.js';
// Shared by /mcp, /api/play and /api/charts. Exports no onRequest*, so Pages
// does not turn this file into a route.
export const SITE='https://dialadead.com';
export const CORS={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'GET, POST, OPTIONS',
  'Access-Control-Allow-Headers':'*','Access-Control-Max-Age':'86400'};
export const json=(o,status=200,h={})=>new Response(JSON.stringify(o),{status,headers:{'Content-Type':'application/json; charset=utf-8',...CORS,...h}});
export const isoDay=(back=0)=>new Date(Date.now()-back*864e5).toISOString().slice(0,10);

// ── Show + song index: the site's own static JSON, parsed once per isolate ────
let data=null;
export function load(env,url){
  return data||=(async()=>{
    const get=async p=>{const r=await env.ASSETS.fetch(new URL(p,url));if(!r.ok) throw new Error(p+' '+r.status);return r.json();};
    const [shows,idx]=await Promise.all([get('/shows.json'),get('/songs.json')]);
    const songs=new Map(), byDate=new Map();       // title -> dates, date -> titles
    for(const [name,v] of Object.entries(idx.s)){
      const dates=v.split(',').map(x=>idx.d[parseInt(x,36)]).filter(d=>shows[d]);
      songs.set(name,dates);
      for(const d of dates){if(!byDate.has(d)) byDate.set(d,[]);byDate.get(d).push(name);}
    }
    return {shows,songs,byDate,dates:Object.keys(shows).sort()};
  })().catch(e=>{data=null;throw e;});             // don't cache a failure
}
// "Truckin'", "truckin" and "Truckin’" are one song.
// So is every spelling in the SONG_CANON table.
// The same rule as slug() in build_pages.py.
export const songUrl=n=>'https://dialadead.com/song/'+n.toLowerCase().replace(/['.]/g,'').replace(/&/g,'and').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
export const norm=s=>rawKey(canonSong(s||''));

// ── Play counter (D1, binding name DB) ────────────────────────────────────────
// One row per day + show + song + source, holding a tally. No IP, cookie, user
// agent, time of day or visitor id goes in, so no row describes a person.
// song '' is the show itself. src: web = the site, chat = the in-chat player, embed = the player on other sites,
// agent = an AI tool asked for the show (a lookup, not a listen).
const SCHEMA=`CREATE TABLE IF NOT EXISTS plays(day TEXT NOT NULL,date TEXT NOT NULL,song TEXT NOT NULL DEFAULT '',
src TEXT NOT NULL,n INTEGER NOT NULL DEFAULT 0,done INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(day,date,song,src)) WITHOUT ROWID`;
const TOOLS=`CREATE TABLE IF NOT EXISTS tools(day TEXT NOT NULL,tool TEXT NOT NULL,n INTEGER NOT NULL DEFAULT 0,
failed INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(day,tool)) WITHOUT ROWID`;
export async function withTable(env,fn){
  try{return await fn();}catch(e){
    if(!/no such table/i.test(String(e&&e.message))) throw e;
    await env.DB.batch([env.DB.prepare(SCHEMA),env.DB.prepare(TOOLS)]); return fn();      // first use of a new database
  }
}
export function bump(env,date,songs,src,done){
  const q=()=>env.DB.batch(songs.map(s=>env.DB.prepare(
    `INSERT INTO plays(day,date,song,src,n,done) VALUES(?1,?2,?3,?4,?5,?6)
     ON CONFLICT(day,date,song,src) DO UPDATE SET n=n+?5,done=done+?6`).bind(isoDay(),date,s,src,done?0:1,done?1:0)));
  return withTable(env,q);
}
// One tally per day and tool name. Callers pass only names from our own list.
export const bumpTool=(env,tool,failed)=>withTable(env,()=>env.DB.prepare(`INSERT INTO tools(day,tool,n,failed) VALUES(?1,?2,1,?3)
  ON CONFLICT(day,tool) DO UPDATE SET n=n+1,failed=failed+?3`).bind(isoDay(),tool,failed?1:0).run());
export async function usage(env,days){
  if(!env.DB) return null;
  const r=await withTable(env,()=>env.DB.prepare(`SELECT tool,SUM(CASE WHEN day>=?1 THEN n ELSE 0 END) uses,SUM(CASE WHEN day>=?1 THEN failed ELSE 0 END) no_result,
    SUM(CASE WHEN day<?1 THEN n ELSE 0 END) previous FROM tools WHERE day>=?2 GROUP BY tool HAVING uses>0 ORDER BY uses DESC,tool`).bind(isoDay(days-1),isoDay(days*2-1)).all());
  return {days,from:isoDay(days-1),to:isoDay(),note:'How often AI apps used each tool. Totals only: nothing about who asked or what they asked for.',tools:r.results};
}
// Titles come from the public, so only ones the index lists for that night are
// kept: nobody can write their own text into a chart that people and AIs read.
export function knownSongs(d,date,track){
  const have=new Map((d.byDate.get(date)||[]).map(s=>[norm(s),s]));
  return [...new Set(String(track||'').slice(0,200).split('>').map(p=>have.get(norm(p))).filter(Boolean))];
}
export async function charts(env,d,days=7){
  if(!env.DB) return null;
  const from=isoDay(days-1), prev=isoDay(days*2-1);
  const sql=(col,where)=>env.DB.prepare(`SELECT ${col} k,SUM(CASE WHEN day>=?1 THEN n ELSE 0 END) plays,
    SUM(CASE WHEN day<?1 THEN n ELSE 0 END) before,SUM(CASE WHEN day>=?1 THEN done ELSE 0 END) done
    FROM plays WHERE day>=?2 AND ${where} GROUP BY ${col} HAVING plays>0 ORDER BY plays DESC,k LIMIT 25`).bind(from,prev);
  const [shows,songs,asked]=(await withTable(env,()=>env.DB.batch([
    sql('date',"song='' AND src<>'agent'"),sql('song',"song<>'' AND src<>'agent'"),sql('date',"song='' AND src='agent'")]))).map(r=>r.results);
  const show=r=>{const s=d.shows[r.k]||{};return {date:r.k,venue:s.venue||'',city:s.city||'',plays:r.plays,previous:r.before,url:`${SITE}/?date=${r.k}`};};
  return {days,from,to:isoDay(),
    note:'A play is 30+ seconds of listening. Tallies only: no visitor data is stored. asked_by_agents counts AI lookups, not listens.',
    shows:shows.map(show),
    songs:songs.map(r=>({song:r.k,plays:r.plays,previous:r.before,finished_pct:Math.min(100,Math.round(r.done/r.plays*100))})),
    asked_by_agents:asked.map(show)};
}
