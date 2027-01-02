// The music player: answers a call from Asterisk, takes a date from the keypad, plays the night, listens for keys.
// It has no way to place a call. Logs hold the time, the length, the show and errors, never who called.
import {readdirSync,existsSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const ARI=process.env.ARI_URL||'http://127.0.0.1:8088/ari', APP='dialadead', SVC=`http://127.0.0.1:${+process.env.DAD_PORT||8090}`;
const AUTH={Authorization:'Basic '+Buffer.from(`${process.env.ARI_USER}:${process.env.ARI_PASS}`).toString('base64')};
const VOICE=process.env.DAD_VOICE||fileURLToPath(new URL('../voice/recordings',import.meta.url)), MADE=join(process.env.DAD_DATA||'/var/lib/dialadead','voice');
const QUIET=+process.env.DAD_QUIET_MS||20000, LONGEST=4*36e5;      // 20 quiet seconds, four hours
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const ari=async(method,path,q={})=>{
  const r=await fetch(`${ARI}${path}?${new URLSearchParams(q)}`,{method,headers:AUTH,signal:AbortSignal.timeout(8000)});
  if(!r.ok&&r.status!==404) throw new Error(`ari ${method} ${path} ${r.status}`); return r.status===200?r.json():null;
};
const svc=async(method,path,body)=>{
  const r=await fetch(SVC+path,{method,...(body?{body:JSON.stringify(body)}:{}),signal:AbortSignal.timeout(40000)});
  return {ok:r.ok,status:r.status,...await r.json()};
};

// Bertha's recordings. greet_1, greet_2 are two ways to say one thing: never the same one twice running.
const clips={}, last={};
for(const f of readdirSync(VOICE)){const m=f.match(/^(.+)_(\d+)\.wav$/); if(m) (clips[m[1]]||=[]).push(f.slice(0,-4));}
function say(kind){
  const all=clips[kind]; if(!all) return existsSync(join(VOICE,kind+'.wav'))?join(VOICE,kind):null;
  const some=all.length>1?all.filter(c=>c!==last[kind]):all; return join(VOICE,last[kind]=some[Math.floor(Math.random()*some.length)]);
}
// Made on this machine by voice/make_voices.py: every night, every song. Missing ones are left out.
const made=n=>existsSync(join(MADE,n+'.wav'))?join(MADE,n):null;
const showClip=d=>made('show_'+d);
const songClips=t=>t.split('>').map(s=>made('song_'+s.trim().toLowerCase().replace(/[^a-z0-9]+/g,'_').replace(/^_|_$/g,''))).filter(Boolean);

const calls=new Map(), plays=new Map();
class Gone extends Error{}
class Call{
  constructor(id){Object.assign(this,{id,turn:0,keys:'',mode:'menu',show:null,pos:0,began:Date.now(),heard:[]});
    this.timers=[setTimeout(()=>this.limit(),LONGEST-5*60000),setTimeout(()=>this.bye(),LONGEST)];}
  // Anything new the caller does starts a new turn, and whatever the old turn was in the middle of stops.
  async act(fn){
    const turn=++this.turn; clearTimeout(this.wait);
    const on=()=>{if(turn!==this.turn||this.over) throw new Gone();};
    try{await this.hush();on();await fn(on);}
    catch(e){if(e instanceof Gone||this.over) return; console.error('call',e.message);
      if(turn===this.turn) await this.play([say('trouble')]).catch(()=>{}).then(()=>{if(turn===this.turn) this.listen();});}
  }
  async hush(){const p=this.playing; this.playing=null; if(p){plays.delete(p.id);p.done('stopped');await ari('DELETE','/playbacks/'+p.id).catch(()=>{});}}
  // Plays a list of files; gives 'finished', 'failed' or 'stopped'.
  async play(list,offset=0){
    list=list.filter(Boolean); if(!list.length||this.over) return 'finished';
    const id=`p${Date.now()}${Math.random().toString(36).slice(2,8)}`; let done; const p=this.playing={id,t0:null,from:offset}; const end=new Promise(r=>{done=r;}); p.done=done; plays.set(id,p);
    try{await ari('POST',`/channels/${this.id}/play/${id}`,{media:list.map(f=>'sound:'+f).join(','),...(offset?{offsetms:Math.round(offset)}:{})});}catch(e){plays.delete(id);if(this.playing===p) this.playing=null;throw e;}
    const how=await end; plays.delete(id); if(this.playing===p) this.playing=null; return how;
  }
  // Something is being fetched: say so after half a second, then shuffle tapes until it comes.
  async cover(work,on){
    let back=false; const w=Promise.resolve(work).finally(()=>{back=true;}); w.catch(()=>{});
    await Promise.race([w.catch(()=>{}),sleep(500)]); on();
    if(!back){
      const fill=(async()=>{await this.play([say('search')]);for(let t=Date.now(),said=0;!back&&!this.over;){await this.play([say('snd_rummage')]);if(!back&&Date.now()-t>6000*(said+1)&&said++<2) await this.play([say('still')]);}})().catch(()=>{});
      await w.catch(()=>{}); on(); await this.hush(); await fill; on();
    }
    return w;
  }
  listen(first=true){                                       // waiting for the caller
    clearTimeout(this.wait); const turn=this.turn;
    this.wait=setTimeout(()=>{if(turn!==this.turn) return; this.act(async on=>{if(first&&!this.ended){await this.play([say('quiet')]);on();this.listen(false);}else await this.bye();});},QUIET);
  }
  async start(){await this.act(async on=>{await this.play([say('key_greet')]);on();this.listen();});}
  async bye(){clearTimeout(this.wait);this.turn++;await this.hush();await this.play([say('bye')]).catch(()=>{});if(!this.over) await ari('DELETE','/channels/'+this.id).catch(()=>{});}
  async limit(){if(this.mode==='music') this.act(async on=>{this.note();await this.play([say('limit')]);on();await this.music(on,this.pos);});}

  // ── Keys ──
  key(k){
    clearTimeout(this.keyWait);
    if(this.mode==='music'&&!this.keys){
      if(k==='#') return this.skip(1);
      if(k==='*') return this.pause();
      // 0 and 1 are commands, and also how a date begins. Wait a moment to see which.
      if(k==='0'||k==='1'){this.keys=k;this.keyWait=setTimeout(()=>{this.keys='';k==='0'?this.what():this.skip(-1);},900);}
      return;
    }
    if(k==='*'){this.keys=''; if(this.mode==='music') return this.pause(); return this.show?this.resume():this.act(async on=>{await this.play([say('key_date')]);on();this.listen();});}
    if(k==='#'){this.keys=''; return this.mode==='music'?this.skip(1):undefined;}
    this.keys+=k;
    if(this.mode==='menu'&&this.keys.length===1) this.act(async()=>{});   // stop talking and listen
    if(this.keys.length===6){const six=this.keys;this.keys='';return this.dial(six);}
    this.keyWait=setTimeout(()=>{const had=this.keys;this.keys='';
      if(this.mode==='music'){if(/^1+$/.test(had)) this.skip(-1,had.length);else if(/^0+$/.test(had)) this.what();return;}   // pressed twice, not a date
      this.act(async on=>{await this.play([say('key_date')]);on();this.listen();});},this.mode==='music'&&this.keys.length===2?2500:6000);
  }
  dial(six){return this.act(async on=>{
    this.note(); this.mode='menu'; this.ended=false;
    const d=await svc('GET','/date/'+six); on();
    if(!d.ok){await this.play([join(VOICE,d.why==='year'?'baddate_1':'baddate_2')]);on();return this.listen();}
    const date=d.found?d.date:d.nearest[0], got=svc('POST',`/calls/${this.id}/offer`,{date});    // the tape loads while she says what it is
    got.catch(()=>{});
    await this.play([d.found?null:say('nodate'),showClip(date)||say('ok')]); on();
    const o=await this.cover(got,on); on(); if(!o.ok) return this.stuck(on);
    const q=await svc('POST',`/calls/${this.id}/queue`,{date}); on(); if(!q.ok) return this.stuck(on);
    const ready=svc('GET',`/calls/${this.id}/current`); ready.catch(()=>{}); this.show=date; this.heard.push(date);
    await this.play([o.fallback?say('home_tape'):null,o.partial?say('partial'):null,this.told?null:say('key_help'),say('play')]); on(); this.told=true;
    const c=await this.cover(ready,on); on(); if(!c.ok) return this.stuck(on);
    await this.music(on);
  });}
  async stuck(on){this.show=null;await this.play([say('archive_down')]);on();this.listen();}
  note(){const p=this.playing; if(this.mode==='music'&&p?.music) this.pos=p.from+(p.t0?Date.now()-p.t0:0);}   // where we are in the song

  // ── Music ──
  async music(on,from=0){
    this.mode='music'; this.ended=false;
    for(;;){
      const c=await this.cover(svc('GET',`/calls/${this.id}/current`),on); on(); if(!c.ok) return this.stuck(on);
      if(from>=c.seconds*1000&&c.complete) from=Math.max(0,c.seconds*1000-500);
      const run=this.play([c.audio],from); if(this.playing) this.playing.music=true;
      const p=this.playing, how=await run; on(); if(how==='failed'){await sleep(400);on();throw new Error('playback failed');}   // a hang-up looks like this too, and then on() stops here
      // The file may have ended only because the rest had not arrived yet.
      const at=p.from+(p.t0?Date.now()-p.t0:0), now=await svc('GET',`/calls/${this.id}/current`); on();
      if(now.ok&&!c.complete&&at<now.seconds*1000-1500){from=at;continue;}
      from=0; const n=await svc('POST',`/calls/${this.id}/next`); on();
      if(!n.ok) return this.stuck(on);
      if(n.end){this.mode='menu';this.show=null;this.ended=true;await this.play([say('key_end')]);on();return this.listen();}
    }
  }
  skip(by,times=1){this.note();return this.act(async on=>{
    let r; for(let i=0;i<times;i++) r=await svc('POST',`/calls/${this.id}/${by>0?'next':'previous'}`); on();
    if(r.end){await this.play([say('last')]);on();return this.music(on,this.pos);}
    if(r.start){await this.play([say('first')]);on();return this.music(on);}
    await this.play([say(by>0?'skip':'prev')]);on();await this.music(on);
  });}
  pause(){this.note();this.mode='menu';return this.act(async on=>{await this.play([say('key_back')]);on();this.listen();});}
  resume(){return this.act(async on=>{await this.play([say('resume')]);on();await this.music(on,Math.max(0,this.pos-1000));});}
  what(){this.note();return this.act(async on=>{
    const c=await svc('GET',`/calls/${this.id}/current`);on();const song=c.ok?songClips(c.title):[], night=c.ok?showClip(c.date):null;
    await this.play(song.length?[say('nowplaying'),...song,night&&say('from'),night]:[say('nowplaying'),night]);on();await this.music(on,this.pos);
  });}
  async close(){
    if(this.over) return; this.over=true; this.turn++; [this.wait,this.keyWait,...this.timers].forEach(clearTimeout); this.playing?.done('stopped');
    await svc('POST',`/calls/${this.id}/end`).catch(()=>{});
    console.log(JSON.stringify({call:new Date(this.began).toISOString(),minutes:Math.round((Date.now()-this.began)/6e3)/10,shows:this.heard}));
  }
}

const ON={
  StasisStart(e){const c=new Call(e.channel.id);calls.set(c.id,c);c.start();},
  StasisEnd(e){const c=calls.get(e.channel.id);calls.delete(e.channel.id);c?.close();},
  ChannelDtmfReceived(e){calls.get(e.channel.id)?.key(e.digit);},
  PlaybackStarted(e){const p=plays.get(e.playback.id);if(p&&!p.t0) p.t0=Date.now();},
  PlaybackFinished(e){plays.get(e.playback.id)?.done(e.playback.state==='failed'?'failed':'finished');},
};
function connect(){
  const ws=new WebSocket(`${ARI.replace(/^http/,'ws')}/events?app=${APP}&api_key=${process.env.ARI_USER}:${process.env.ARI_PASS}`);
  ws.onopen=async()=>{console.log('player ready');
    // Calls left over from a restart have nobody looking after them.
    for(const c of (await ari('GET','/channels').catch(()=>null))||[]) if(c.dialplan?.app_name==='Stasis'&&!calls.has(c.id)) ari('DELETE','/channels/'+c.id).catch(()=>{});};
  ws.onmessage=m=>{const e=JSON.parse(m.data);try{ON[e.type]?.(e);}catch(x){console.error(e.type,x);}};
  ws.onerror=()=>{};
  ws.onclose=()=>{for(const c of calls.values()) c.close();calls.clear();setTimeout(connect,2000);};
}
connect();
