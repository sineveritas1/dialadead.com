// The player: answers a call from Asterisk, talks with the caller, plays the night, and listens the whole time, to voice and to keys.
// Every call is its own Call object, so any number can run side by side.
// It has no way to place a call. Logs hold the time, the length, the show and errors, never who called.
import {readdirSync,existsSync,readFileSync,writeFileSync} from 'node:fs';
import net from 'node:net';
import {randomUUID} from 'node:crypto';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {understand,search,answer} from './bertha.mjs';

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
// While she is still working out what was said, only sounds that fit any request.
clips.ponder=clips.think; clips.think=['think_1','think_2','think_4'];
// Made on this machine by voice/make_voices.py: every night, every song. Missing ones are left out.
const made=n=>existsSync(join(MADE,n+'.wav'))?join(MADE,n):null;
const showClip=d=>made('show_'+d);
const songClips=t=>t.split('>').map(s=>made('song_'+s.trim().toLowerCase().replace(/[^a-z0-9]+/g,'_').replace(/^_|_$/g,''))).filter(Boolean);

// ── The ears and the live voice: voice.py, over one local connection shared by every call ──
const voice={up:false,n:0,waiting:new Map(),
  send(o){if(this.up) this.sock.write(JSON.stringify(o)+'\n');},
  // Words nobody recorded ahead of time, in the same voice. null if it can't.
  speak(text){if(!this.up||!text) return Promise.resolve(null); return new Promise(r=>{const req=++this.n,t=setTimeout(()=>{this.waiting.delete(req);r(null);},20000);this.waiting.set(req,f=>{clearTimeout(t);r(f);});this.send({say:text,req});});},
  connect(){
    const s=this.sock=net.connect(+process.env.DAD_VOICE_PORT||8092,'127.0.0.1'); let buf='';
    s.on('connect',()=>{this.up=true;console.log('ears ready');});
    s.on('data',b=>{buf+=b;let i;while((i=buf.indexOf('\n'))>=0){const o=JSON.parse(buf.slice(0,i));buf=buf.slice(i+1);if(o.req){this.waiting.get(o.req)?.(o.file);this.waiting.delete(o.req);}else byEar.get(o.call)?.heard_(o);}});
    s.on('error',()=>{}); s.on('close',()=>{this.up=false;for(const f of this.waiting.values()) f(null);this.waiting.clear();for(const c of calls.values()) c.deaf();setTimeout(()=>this.connect(),2000);});
  }};
const MONTHS='January February March April May June July August September October November December'.split(' '), ORDS='first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth twenty-first twenty-second twenty-third twenty-fourth twenty-fifth twenty-sixth twenty-seventh twenty-eighth twenty-ninth thirtieth thirty-first'.split(' ');
const sayDate=d=>{const [y,m,x]=d.split('-').map(Number),o=y%10;return `${MONTHS[m-1]} ${ORDS[x-1]}, nineteen ${{6:'sixty',7:'seventy',8:'eighty',9:'ninety'}[Math.floor(y%100/10)]}${o?'-'+'zero one two three four five six seven eight nine'.split(' ')[o]:''}`;};
const show=async(d,at)=>showClip(d)||await voice.speak(`${sayDate(d)}.${at?` ${at.venue}. ${at.city.replace(/,.*$/,'')}.`:''}`);
const songs=async t=>{const c=songClips(t);return c.length?c:[await voice.speak(t.split('>').map(x=>x.trim()).slice(0,3).join(', into ')+'.')];};

// Calls from outside cost money by the minute, so they share a daily allowance. Phones in the house don't count.
const CAP=+process.env.DAD_DAILY_MINUTES||600, TALLY=join(process.env.DAD_DATA||'/var/lib/dialadead','minutes.json'), today=()=>new Date().toISOString().slice(0,10);
const used=()=>{try{const t=JSON.parse(readFileSync(TALLY,'utf8'));return t.day===today()?t.minutes:0;}catch{return 0;}};
const outside=()=>used()+[...calls.values()].filter(c=>c.paid).reduce((a,c)=>a+(Date.now()-c.began)/6e4,0);

const calls=new Map(), plays=new Map(), byEar=new Map(), started=new Map();
class Gone extends Error{}
class Call{
  constructor(id){Object.assign(this,{id,turn:0,keys:'',mode:'menu',show:null,pos:0,began:Date.now(),heard:[],offer:null,list:[],passed:new Set(),talk:[],missed:0});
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
  async cover(work,on,first='search'){
    let back=false; const w=Promise.resolve(work).finally(()=>{back=true;}); w.catch(()=>{});
    await Promise.race([w.catch(()=>{}),sleep(first==='think'?300:500)]); on();
    if(!back){
      let words=!!first;                                     // a few words are left to finish, the rummaging is cut off at once
      const fill=(async()=>{if(first){this.filled=Date.now();await this.play([say(first)]);}words=false;for(let t=Date.now(),said=0;!back&&!this.over;){await this.play([say('snd_rummage')]);if(!back&&Date.now()-t>6000*(said+1)&&said++<2){words=true;await this.play([say(first==='think'||first==='ponder'?'chatwait':'still')]);words=false;}}})().catch(()=>{});
      await w.catch(()=>{}); on(); if(!words) await this.hush(); await fill; on();
    }
    return w;
  }
  listen(first=true){                                       // waiting for the caller
    clearTimeout(this.wait); const turn=this.turn;
    this.wait=setTimeout(()=>{if(turn!==this.turn) return; this.act(async on=>{if(first&&!this.ended){await this.play([say('quiet')]);on();this.listen(false);}else await this.bye();});},QUIET);
  }
  async start(){
    if(this.paid&&outside()>=CAP){await this.play([join(VOICE,'trouble_2')]).catch(()=>{});return ari('DELETE','/channels/'+this.id).catch(()=>{});}
    const ears=await this.hearing(); this.ear('talk');
    await this.act(async on=>{await this.play([say(ears?'greet':'key_greet')]);on();this.listen();});
  }

  // ── Listening ──
  // A copy of the caller's side only goes to voice.py. The music is on the other side, so she never hears it from here.
  async hearing(){
    if(!voice.up||[...calls.values()].filter(c=>c.ears).length>=(+process.env.DAD_TALKERS||8)) return false;      // past that, the keypad still works
    try{
      this.ears=randomUUID(); byEar.set(this.ears,this);
      const ext='ear-'+this.ears, tap='tap-'+this.ears, both=[ext,tap].map(id=>new Promise((r,x)=>{const t=setTimeout(()=>{started.delete(id);x(new Error('no answer from the ears'));},4000);started.set(id,()=>{clearTimeout(t);r();});})); both.forEach(p=>p.catch(()=>{}));
      await ari('POST','/channels/externalMedia',{app:APP,channelId:ext,external_host:`127.0.0.1:${+process.env.DAD_EARS_PORT||8091}`,encapsulation:'audiosocket',transport:'tcp',format:'slin',data:this.ears});
      await ari('POST',`/channels/${this.id}/snoop/${tap}`,{app:APP,spy:'in',whisper:'none'});
      await Promise.all(both); const b=this.bridge='hear-'+this.ears; await ari('POST','/bridges/'+b,{type:'mixing'}); await ari('POST',`/bridges/${b}/addChannel`,{channel:`${ext},${tap}`}); return true;
    }catch(e){console.error('ears',e.message);this.deaf();return false;}
  }
  ear(mode){if(this.ears) voice.send({call:this.ears,mode});}
  deaf(){const e=this.ears; if(!e) return; this.ears=null; byEar.delete(e); this.said?.('');
    voice.send({call:e,mode:'off'}); for(const c of ['ear-'+e,'tap-'+e]) ari('DELETE','/channels/'+c).catch(()=>{}); if(this.bridge) ari('DELETE','/bridges/'+this.bridge).catch(()=>{}); this.bridge=null;}
  heard_(o){
    if(this.over||this.grave) return;
    if(o.ev==='spot'){if(this.mode!=='music') return; return o.text==='skip'?this.skip(1):o.text==='back'?this.skip(-1):o.text==='what'?this.what():o.text==='bye'?this.bye():this.pause();}
    if(this.mode==='music'||this.keys) return;
    // The caller started talking: stop and listen. What they say is written down a moment after they finish.
    if(o.ev==='start'){this.cut=!!this.playing; this.said?.(''); const w=this.words=new Promise(r=>{this.said=r;}); this.turn++; clearTimeout(this.wait); this.hush(); this.wait=setTimeout(()=>{if(this.words===w) this.said('');},20000); return;}
    if(o.ev==='end'){const w=this.words; if(w) this.act(async on=>{const t=await this.cover(w,on,'think'); on(); this.words=null; await this.reply(t,on);});return;}
    if(o.ev==='said') this.said?.(o.text);
  }

  // ── Talking ──
  async reply(text,on){
    const u=understand(text,{offer:this.offer,paused:!!this.show}), say1=async(k,...more)=>{await this.play([say(k),...more]);on();this.listen();};
    if(u.do!=='unclear') this.missed=0; if(text) this.starting=false; if(text) this.talk.push({role:'user',content:text.slice(0,300)});
    switch(u.do){
      case 'unclear': if(!text&&this.starting&&this.show) return this.music(on,this.pos);      // a cough while the tape was starting
        if(!text&&!this.cut) return this.listen(); if(++this.missed>=2){this.missed=0;await this.play([join(VOICE,'unclear_4')]);}else await this.play([join(VOICE,'unclear_'+(1+Math.floor(Math.random()*3)))]); on(); return this.listen();
      case 'crisis': this.offer=null;this.list=[];this.show=null; this.grave=true;this.ear('off');               // said in full: nothing cuts it short
        try{await this.play([say('crisis')]);}finally{this.grave=false;this.ear('talk');} on(); return this.listen();   // and no music until they ask
      case 'yes': if(this.offer) return this.begin(this.offer,on); if(this.show) return this.goOn(on); return say1('ask');
      case 'no': if(this.offer||this.list.length){if(this.offer) this.passed.add(this.offer.date);return this.next(on,'another');} return say1('ask');
      case 'again': return this.offer?this.propose(on):say1('ask');
      case 'hello': return say1(this.show?'back':'hi');
      case 'resume': return this.goOn(on);
      case 'skip': return this.skip(1); case 'back': return this.skip(-1); case 'what': return this.what();
      case 'bye': return this.bye();
      case 'who': await this.play([join(VOICE,'who_1')]);on();return this.listen();
      case 'jerry': await this.play([join(VOICE,'who_2')]);on();return this.listen();
      case 'fan': await this.play([join(VOICE,'who_3')]);on();return this.listen();
      case 'help': await this.play([join(VOICE,'help_1'),join(VOICE,'help_3')]);on();return this.listen();
      case 'why': return this.chat(text,on,this.offer||{date:this.show});
      case 'chat': return this.chat(text,on);
      case 'find':{
        const r=await this.cover(search(u),on,Date.now()-(this.filled||0)<5000?null:'search'); on();
        this.list=r.list.filter(x=>r.list.length===1||!this.passed.has(x.date));
        if(!this.list.length){this.offer=null; if(r.years) await this.play([join(VOICE,'baddate_1')]);else await this.play([say('nomatch')]); on(); return this.listen();}
        return this.next(on,r.near?'nodate':r.loose?'loose':r.surprise?'surprise':null);
      }
      default: return say1(u.do);                            // thanks, record, free, credit
    }
  }
  async next(on,lead){
    this.offer=this.list.shift()||null; if(!this.offer){await this.play([say('ask')]);on();return this.listen();}
    return this.propose(on,lead);
  }
  // One show, with its date and place. The tape starts loading the moment she names it.
  async propose(on,lead){
    const o=this.offer, got=svc('POST',`/calls/${this.id}/offer`,{date:o.date,song:o.song}); got.catch(()=>{});
    const at=got.then(g=>g.ok?g:null,()=>null), night=showClip(o.date)||await this.cover(at.then(g=>show(o.date,g)),on,null); on();
    const song=o.song?await songs(o.song):[]; on();
    this.talk.push({role:'assistant',content:`How about ${o.song?o.song+' from ':''}${o.date}?`});
    await this.play([say(lead||'offer'),...song,song.length?say('from'):null,night,say('want')]); on(); this.listen();
  }
  async goOn(on){await this.play([say('resume')]);on();await this.music(on,Math.max(0,this.pos-1000));}
  async begin(o,on){
    const q=svc('POST',`/calls/${this.id}/queue`,{date:o.date,song:o.song}); q.catch(()=>{});
    await this.play([say('ok')]); on(); const r=await this.cover(q,on); on(); if(!r.ok) return this.stuck(on);
    this.offer=null; this.show=o.date; this.heard.push(o.date); this.pos=0; this.starting=true;
    const ready=svc('GET',`/calls/${this.id}/current`); ready.catch(()=>{});
    await this.play([r.fallback?say('home_tape'):null,r.partial&&!o.song?say('partial'):null,this.told?null:say('tip'),say('play')]); on(); this.told=true;
    const c=await this.cover(ready,on); on(); if(!c.ok) return this.stuck(on);
    if(c.fallback&&!r.fallback){await this.play([say('home_tape')]);on();}                     // the Archive went quiet in between
    await this.music(on);
  }
  // Open conversation: each sentence is spoken as soon as it is ready.
  async chat(text,on,about){
    const gen=answer(text,{about,talk:this.talk.slice(0,-1)}); let all='';
    for(;;){
      const nextOne=(async()=>{const n=await gen.next();return n.done?null:{s:n.value,f:await voice.speak(n.value)};})(); nextOne.catch(()=>{});
      const n=await this.cover(nextOne,on,all?null:Date.now()-(this.filled||0)<1500?null:'ponder'); on(); if(!n) break; all+=' '+n.s; await this.play([n.f]); on();
    }
    if(!all) await this.play([say('giveup_music')]); else{this.talk.push({role:'assistant',content:all.trim()}); await this.play([say(about&&this.offer?'want':'ask')]);} on(); this.listen();
  }
  async bye(){clearTimeout(this.wait);this.turn++;await this.hush();await this.play([say('bye')]).catch(()=>{});if(!this.over) await ari('DELETE','/channels/'+this.id).catch(()=>{});}
  async limit(){if(this.mode==='music') this.act(async on=>{this.note();await this.play([say('limit')]);on();await this.music(on,this.pos);});}

  // ── Keys ──
  key(k){
    if(this.grave) return;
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
    this.note(); this.menu(); this.ended=false; this.offer=null; this.list=[];
    const d=await svc('GET','/date/'+six); on();
    if(!d.ok){await this.play([join(VOICE,d.why==='year'?'baddate_1':'baddate_2')]);on();return this.listen();}
    const date=d.found?d.date:d.nearest[0], got=svc('POST',`/calls/${this.id}/offer`,{date});    // the tape loads while she says what it is
    got.catch(()=>{});
    await this.play([d.found?null:say('nodate'),await show(date,d.found?d:null)||say('ok')]); on();
    const o=await this.cover(got,on); on(); if(!o.ok) return this.stuck(on);
    const q=await svc('POST',`/calls/${this.id}/queue`,{date}); on(); if(!q.ok) return this.stuck(on);
    const ready=svc('GET',`/calls/${this.id}/current`); ready.catch(()=>{}); this.show=date; this.heard.push(date);
    await this.play([o.fallback?say('home_tape'):null,o.partial?say('partial'):null,this.told?null:say('key_help'),say('play')]); on(); this.told=true;
    const c=await this.cover(ready,on); on(); if(!c.ok) return this.stuck(on); if(c.fallback&&!o.fallback){await this.play([say('home_tape')]);on();}
    await this.music(on);
  });}
  async stuck(on){this.show=null;this.menu();await this.play([say('archive_down')]);on();this.listen();}
  menu(){this.mode='menu';this.ear('talk');}
  note(){const p=this.playing; if(this.mode==='music'&&p?.music) this.pos=p.from+(p.t0?Date.now()-p.t0:0);}   // where we are in the song

  // ── Music ──
  async music(on,from=0){
    this.mode='music'; this.ended=this.starting=false; this.ear('music');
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
      if(n.end){this.menu();this.show=null;this.ended=true;await this.play([say(this.ears?'end':'key_end')]);on();return this.listen();}
    }
  }
  skip(by,times=1){this.note();return this.act(async on=>{
    let r; for(let i=0;i<times;i++) r=await svc('POST',`/calls/${this.id}/${by>0?'next':'previous'}`); on();
    if(r.end){await this.play([say('last')]);on();return this.music(on,this.pos);}
    if(r.start){await this.play([say('first')]);on();return this.music(on);}
    await this.play([say(by>0?'skip':'prev')]);on();await this.music(on);
  });}
  pause(){this.note();this.menu();return this.act(async on=>{await this.play([say(this.ears?'back':'key_back')]);on();this.listen();});}
  resume(){return this.act(async on=>{await this.play([say('resume')]);on();await this.music(on,Math.max(0,this.pos-1000));});}
  what(){this.note();return this.act(async on=>{
    const c=await svc('GET',`/calls/${this.id}/current`);on();const [song,night]=c.ok?await Promise.all([songs(c.title),show(c.date,c)]):[[],null];on();
    await this.play(song.length?[say('nowplaying'),...song,night&&say('from'),night]:[say('nowplaying'),night]);on();await this.music(on,this.pos);
  });}
  async close(){
    if(this.over) return; this.over=true; this.turn++; [this.wait,this.keyWait,...this.timers].forEach(clearTimeout); this.playing?.done('stopped'); this.deaf();
    await svc('POST',`/calls/${this.id}/end`).catch(()=>{});
    if(this.paid) try{writeFileSync(TALLY,JSON.stringify({day:today(),minutes:Math.round((used()+(Date.now()-this.began)/6e4)*10)/10}));}catch(e){console.error('minutes',e.message);}
    console.log(JSON.stringify({call:new Date(this.began).toISOString(),minutes:Math.round((Date.now()-this.began)/6e3)/10,shows:this.heard}));
  }
}

const ON={
  StasisStart(e){const ok=started.get(e.channel.id);if(/^(ear|tap)-/.test(e.channel.id)){started.delete(e.channel.id);return ok?.();}
    const c=new Call(e.channel.id);c.paid=/^PJSIP\/voipms/.test(e.channel.name);calls.set(c.id,c);c.start();},
  StasisEnd(e){const c=calls.get(e.channel.id);calls.delete(e.channel.id);c?.close();},
  ChannelDtmfReceived(e){calls.get(e.channel.id)?.key(e.digit);},
  PlaybackStarted(e){const p=plays.get(e.playback.id);if(p&&!p.t0) p.t0=Date.now();},
  PlaybackFinished(e){plays.get(e.playback.id)?.done(e.playback.state==='failed'?'failed':'finished');},
};
function connect(){
  const ws=new WebSocket(`${ARI.replace(/^http/,'ws')}/events?app=${APP}&api_key=${process.env.ARI_USER}:${process.env.ARI_PASS}`);
  ws.onopen=async()=>{console.log('player ready');
    // Calls left over from a restart have nobody looking after them.
    for(const c of (await ari('GET','/channels').catch(()=>null))||[]) if((c.dialplan?.app_name==='Stasis'||/^(ear|tap)-/.test(c.id))&&!calls.has(c.id)) ari('DELETE','/channels/'+c.id).catch(()=>{});};
  ws.onmessage=m=>{const e=JSON.parse(m.data);try{ON[e.type]?.(e);}catch(x){console.error(e.type,x);}};
  ws.onerror=()=>{};
  ws.onclose=()=>{for(const c of calls.values()) c.close();calls.clear();setTimeout(connect,2000);};
}
voice.connect(); connect();
