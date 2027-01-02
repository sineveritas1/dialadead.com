// The show service: remembers what each call chose and gets the audio ready. Also serves the local MCP at /mcp.
// Listens on this machine only. Nothing about the caller is kept: a call is just the ID the phone server gave it.
import http from 'node:http';
import net from 'node:net';
import {spawn} from 'node:child_process';
import {createWriteStream} from 'node:fs';
import {readFile,rm,mkdir,stat,statfs,access} from 'node:fs/promises';
import {join} from 'node:path';
import {DATA,tracksOf,shows,serveMcp,norm} from './local.mjs';

const PORT=+process.env.DAD_PORT||8090, LIB=join(DATA,'library'), STREAM=join(DATA,'stream');
const RATE=8000;                                         // u-law: 8,000 bytes is one second
const AHEAD=5*RATE;                                      // start playing once 5 seconds are in hand
const LOUD='loudnorm=I=-18:TP=-3:LRA=11,aresample=8000'; // the same level as Bertha's voice
const SKIP=/^(tuning|dead air)$/i;
const has=f=>access(f).then(()=>true,()=>false), sleep=ms=>new Promise(r=>setTimeout(r,ms));
const safe=f=>f.replace(/\.mp3$/i,'').replace(/[^A-Za-z0-9_-]/g,'_');   // the same rule as safe() in library.py
class Nope extends Error{constructor(status,body){super(body.error);this.status=status;this.body=body;}}

// ── Is the Archive answering? After a failure, don't make the next caller wait to find out. ──
let downUntil=0;
const archiveUp=()=>Date.now()>downUntil;

// ── The library: audience tapes kept here, listed in local.json by library.py ──
let local={}, localAt=0;
async function library(){
  const f=join(DATA,'local.json');
  try{const t=(await stat(f)).mtimeMs; if(t!==localAt){local=JSON.parse(await readFile(f,'utf8'));localAt=t;}}catch{}
  return local;
}
const kept=id=>has(join(LIB,id,'done.json'));

// ── Streamed tracks: into a temporary file while it plays, deleted after ──
class Stream{
  constructor(url,base){this.url=url;this.base=base;this.complete=false;this.failed=null;this.stop=new AbortController();this.run();}
  bytes(){return stat(this.base+'.ulaw').then(s=>s.size,()=>0);}
  async run(){
    const ff=this.ff=spawn('nice',['-n','10','ffmpeg','-v','error','-nostdin','-y','-f','mp3','-i','pipe:0','-vn','-ac','1','-af',LOUD,'-ar',String(RATE),'-f','mulaw','-flush_packets','1',this.base+'.ulaw'],{stdio:['pipe','ignore','pipe']});
    let err=''; ff.stderr.on('data',d=>{err=(err+d).slice(-300);}); ff.stdin.on('error',()=>{});
    const ended=new Promise(r=>{ff.on('close',r);ff.on('error',e=>{err=e.message;r(1);});});
    try{
      let got=0,total=null;
      for(let tries=0;;){
        try{
          // A connection that goes quiet for 15 seconds is dropped and picked up where it stopped.
          const quiet=new AbortController(), sig=AbortSignal.any([this.stop.signal,quiet.signal]);
          let t=setTimeout(()=>quiet.abort(),15000);
          try{
            const r=await fetch(this.url,{headers:got?{Range:`bytes=${got}-`}:{},signal:sig});
            if(!r.ok||(got&&r.status!==206)) throw Object.assign(new Error('archive.org '+r.status),{final:r.status>=400&&r.status<500&&r.status!==429});
            total??=+r.headers.get('content-length')||null;
            for await(const b of r.body){clearTimeout(t);t=setTimeout(()=>quiet.abort(),15000);
              got+=b.length; if(!ff.stdin.write(b)) await Promise.race([new Promise(k=>ff.stdin.once('drain',k)),ended]);}
          }finally{clearTimeout(t);}
          if(total&&got<total) throw new Error('cut short');
          break;
        }catch(e){if(this.stop.signal.aborted||e.final||++tries>3) throw e; await sleep(400*tries);}
      }
      downUntil=0; ff.stdin.end(); const code=await ended;
      if(code) throw new Error('ffmpeg: '+(err.trim()||code));
      this.complete=true;
    }catch(e){
      ff.stdin.destroy(); ff.kill();
      if(!this.stop.signal.aborted){this.failed=e.message;console.error('stream',e.message);if(!/ffmpeg|archive.org 4/.test(e.message)) downUntil=Date.now()+60000;}
    }
  }
  // Ready to play, or not coming.
  async ready(ms=15000){
    for(const t=Date.now();Date.now()-t<ms;await sleep(60)){
      if(this.complete||await this.bytes()>=AHEAD) return true;
      if(this.failed) return false;
    }
    return false;
  }
  async drop(){this.stop.abort();this.ff?.kill();await rm(this.base+'.ulaw',{force:true}).catch(()=>{});}
}

// ── Calls ──
const calls=new Map(); let n=0;
// The site's usual tape when it can be had; the one kept at home when it can't.
async function pick(date,home=false){
  const all=await shows(), show=all[date]; if(!show) throw new Nope(404,{error:'no tape from that night',...await nearest(date)});
  const at=(await library())[date]?.id, here=at&&await kept(at)?at:null;
  const tape=async(id,source)=>{
    const ts=await tracksOf(id); if(!ts.length) throw new Error('no tracks');
    return {date,venue:show.venue,city:show.city,id,source,type:source==='local'&&id!==show.id?'aud':show.type,
      fallback:id!==show.id,partial:id===show.id&&!!show.partial,tracks:ts.map(t=>({name:t.name,length:t.length,url:t.url,file:decodeURIComponent(t.url.split('/').pop())}))};
  };
  if(here===show.id) return tape(here,'local');
  if(!home&&archiveUp()) try{return await tape(show.id,'stream');}catch(e){console.error('metadata',e.message);downUntil=Date.now()+60000;}
  if(here) return tape(here,'local');
  throw new Nope(503,{error:'the Archive is not answering and there is no tape of that night at home'});
}
const isSong=t=>t&&!SKIP.test(t.name.trim());
function step(tape,from,by){for(let i=from;i>=0&&i<tape.tracks.length;i+=by) if(isSong(tape.tracks[i])) return i; return -1;}
function load(call,tape,i){
  if(tape.source==='local'||i<0) return null;
  const k=tape.id+'/'+i; if(!call.streams.has(k)) call.streams.set(k,new Stream(tape.tracks[i].url,join(STREAM,`${process.pid}_${++n}`)));
  return call.streams.get(k);
}
// Keep the track that is on and the one after it. Everything else streamed is deleted.
async function tidy(call){
  const keep=new Set(), want=(t,i)=>{if(t&&i>=0) keep.add(t.id+'/'+i);};
  if(call.now){want(call.now,call.i);want(call.now,step(call.now,call.i+1,1));}
  if(call.offer) want(call.offer,step(call.offer,call.from||0,1));
  for(const [k,s] of call.streams) if(!keep.has(k)){call.streams.delete(k);await s.drop();}
}
const callOf=(id,make)=>{let c=calls.get(id); if(!c){if(!make) throw new Nope(404,{error:'no such call'});calls.set(id,c={streams:new Map(),now:null,offer:null,i:0});} c.seen=Date.now(); return c;};
const about=t=>({date:t.date,venue:t.venue,city:t.city,type:t.type,source:t.source,fallback:t.fallback,partial:t.partial,tracks:t.tracks.length});

async function offer(id,{date,song}){
  const c=callOf(id,true); c.offer=c.now?.date===date?c.now:await pick(date);
  c.from=Math.max(0,song?songAt(c.offer,song):0);
  load(c,c.offer,step(c.offer,c.from,1)); await tidy(c); return about(c.offer);
}
// The song asked for: the longest track by that name, so a reprise or a fragment doesn't win.
function songAt(t,song){
  const q=norm(song), secs=x=>String(x.length||'').split(':').reduce((a,b)=>a*60+ +b,0)||0; let hit=-1;
  t.tracks.forEach((x,i)=>{if(x.name.split('>').some(p=>norm(p)===q)&&(hit<0||secs(x)>secs(t.tracks[hit]))) hit=i;}); return hit;
}
async function queue(id,{date,track,song}){
  const c=callOf(id,true), t=c.offer?.date===date?c.offer:c.now?.date===date?c.now:await pick(date);
  const from=Number.isInteger(track)&&track>0?Math.min(track,t.tracks.length)-1:Math.max(0,song?songAt(t,song):0), i=step(t,from,1); if(i<0) throw new Nope(404,{error:'nothing to play on that tape'});
  c.now=t; c.i=i; c.offer=null; load(c,t,i); await tidy(c); return {...about(t),track:i+1,title:t.tracks[i].name};
}
async function current(id){
  const c=callOf(id); if(!c.now) throw new Nope(409,{error:'nothing chosen yet'});
  for(let again=0;;again++){
    const t=c.now, i=c.i, tr=t.tracks[i]; let audio, complete=true, bytes;
    if(t.source==='local'){audio=join(LIB,t.id,safe(tr.file)); bytes=(await stat(audio+'.ulaw').catch(()=>({size:0}))).size;}
    else{
      const s=load(c,t,i);
      if(await s.ready()){audio=s.base; complete=s.complete; bytes=await s.bytes();}
      else{
        c.streams.delete(t.id+'/'+i); await s.drop();
        if(c.now!==t||c.i!==i) continue;                       // the caller moved on while we waited
        // The stream will not come. Use the tape at home, at the same song if it has it.
        const home=again?null:await pick(t.date,true).catch(()=>null); if(!home||home.source!=='local') throw new Nope(503,{error:'the Archive is not answering'});
        const same=home.tracks.findIndex(x=>x.name===tr.name); c.now=home; c.i=same>=0?same:step(home,0,1); continue;
      }
    }
    if(!bytes) throw new Nope(500,{error:'that track is missing'});
    load(c,t,step(t,i+1,1));                                   // always have the next one coming
    return {audio,title:tr.name,length:tr.length,track:i+1,complete,seconds:Math.round(bytes/RATE*10)/10,...about(t)};
  }
}
async function move(id,by){
  const c=callOf(id); if(!c.now) throw new Nope(409,{error:'nothing chosen yet'});
  const i=step(c.now,c.i+by,by); if(i<0) return {end:by>0,start:by<0,track:c.i+1};
  c.i=i; load(c,c.now,i); await tidy(c); return {track:i+1,title:c.now.tracks[i].name};
}
async function end(id){const c=calls.get(id); if(c){calls.delete(id);await Promise.all([...c.streams.values()].map(s=>s.drop()));} return {ok:true};}
// A call that never said goodbye (a crash, say) is cleared out after five hours.
setInterval(()=>{for(const [id,c] of calls) if(Date.now()-c.seen>5*36e5) end(id);},6e5).unref();

// ── Dates from the keypad: 050877 is May 8, 1977 ──
async function nearest(date){
  const t=Date.parse(date); if(Number.isNaN(t)) return {nearest:[]};
  return {nearest:Object.keys(await shows()).sort((a,b)=>Math.abs(Date.parse(a)-t)-Math.abs(Date.parse(b)-t)).slice(0,3)};
}
async function keyed(six){
  const [,m,d,y]=six.match(/^(\d\d)(\d\d)(\d\d)$/)||[]; if(!m) throw new Nope(400,{error:'six digits, please',why:'digits'});
  if(y<65||y>95) throw new Nope(400,{error:'years run from 65 to 95',why:'year'});
  const date=`19${y}-${m}-${d}`, t=new Date(date+'T00:00:00Z'); if(Number.isNaN(+t)||t.toISOString().slice(0,10)!==date) throw new Nope(400,{error:'not a real date',why:'date'});
  const s=(await shows())[date]; return s?{found:true,date,venue:s.venue,city:s.city,type:s.type,partial:!!s.partial}:{found:false,date,...await nearest(date)};
}
async function health(){
  const ok=async f=>{try{return await f();}catch(e){return {ok:false,error:e.message};}};
  const [ears,mcp,disk,archive,lib,phone]=await Promise.all([
    new Promise(r=>{const s=net.connect(+process.env.DAD_EARS_PORT||8091,'127.0.0.1'),end=ok=>{s.destroy();r(ok?{ok}:{ok,note:'callers get the keypad only'});};s.setTimeout(2000,()=>end(false));s.on('connect',()=>end(true));s.on('error',()=>end(false));}),
    ok(async()=>{const r=await (await serveMcp(new Request('http://localhost/mcp',{method:'POST',body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'find_show',arguments:{query:'1977-05-08'}}})}))).json();return {ok:!!r.result&&!r.result.isError};}),
    ok(async()=>{const s=await statfs(DATA),free=Math.round(s.bavail*s.bsize/1e9);return {ok:free>=5,free_gb:free};}),
    ok(async()=>({ok:(await fetch('https://archive.org/',{method:'HEAD',signal:AbortSignal.timeout(6000)})).ok})),
    ok(async()=>{let c=0;for(const v of new Set(Object.values(await library()).map(x=>x.id))) if(await kept(v)) c++;return {ok:true,nights_at_home:c};}),
    ok(async()=>{const u=process.env.ARI_USER,p=process.env.ARI_PASS;const r=await fetch('http://127.0.0.1:8088/ari/applications/dialadead',{headers:{Authorization:'Basic '+Buffer.from(`${u}:${p}`).toString('base64')},signal:AbortSignal.timeout(3000)});return {ok:r.ok,player:r.ok?'listening':'not connected'};}),
  ]);
  return {ok:mcp.ok&&disk.ok&&phone.ok&&ears.ok,phone,ears,mcp,disk,archive,library:lib,calls:calls.size};
}

// ── The web part ──
const ROUTES={'POST offer':(id,b)=>offer(id,b),'POST queue':(id,b)=>queue(id,b),'GET current':id=>current(id),'POST next':id=>move(id,1),'POST previous':id=>move(id,-1),'POST end':id=>end(id)};
const server=http.createServer(async(q,s)=>{
  const send=(code,o)=>{s.writeHead(code,{'Content-Type':'application/json'});s.end(JSON.stringify(o));};
  try{
    // Only programs on this machine: a web page open in a browser here can't reach in through another name.
    if(!/^(localhost|127\.0\.0\.1)(:\d+)?$/.test(q.headers.host||'')||q.headers.origin) return send(403,{error:'local only'});
    let body=''; for await(const b of q){body+=b; if(body.length>65536) return send(413,{error:'too long'});}
    const p=q.url.split('?')[0], m=p.match(/^\/calls\/([\w.:-]{1,80})\/(\w+)$/), d=p.match(/^\/date\/(\w+)$/);
    if(p==='/mcp'){
      const r=await serveMcp(new Request('http://localhost/mcp',{method:q.method,headers:Object.fromEntries(Object.entries(q.headers).filter(([k])=>!/^(host|connection|content-length|transfer-encoding|expect)$/.test(k))),...(q.method==='POST'?{body}:{})}));
      s.writeHead(r.status,Object.fromEntries(r.headers)); return s.end(Buffer.from(await r.arrayBuffer()));
    }
    if(p==='/health'&&q.method==='GET'){const h=await health(); return send(h.ok?200:503,h);}
    if(d&&q.method==='GET') return send(200,await keyed(d[1]));
    const go=m&&ROUTES[q.method+' '+m[2]]; if(!go) return send(404,{error:'not found'});
    let b={}; if(body) try{b=JSON.parse(body)||{};}catch{return send(400,{error:'not JSON'});}
    if((m[2]==='offer'||m[2]==='queue')&&!/^\d{4}-\d\d-\d\d$/.test(b.date||'')) return send(400,{error:'date must be YYYY-MM-DD'});
    send(200,await go(m[1],b));
  }catch(e){if(e instanceof Nope) return send(e.status,e.body); console.error(e); send(500,{error:'something went wrong'});}
});
await rm(STREAM,{recursive:true,force:true}); await mkdir(STREAM,{recursive:true});
await shows();
server.listen(PORT,'127.0.0.1',()=>console.log(`show service on 127.0.0.1:${PORT}`));
for(const sig of ['SIGTERM','SIGINT']) process.on(sig,async()=>{await Promise.all([...calls.keys()].map(end));process.exit(0);});
