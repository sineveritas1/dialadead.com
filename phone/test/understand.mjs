// What does Bertha make of each request? Needs the show service running.  node phone/test/understand.mjs [more words]
import {readFileSync} from 'node:fs';
import {understand,search,answer} from '../service/bertha.mjs';
const extra=process.argv.slice(2), rows=extra.length?extra.map(s=>['-',s,'']):readFileSync(new URL('requests.csv',import.meta.url),'utf8').trim().split('\n').slice(1).map(l=>l.split(','));
let ok=0,n=0;
for(const [id,says,want] of rows){
  const u=understand(says,{offer:/^(yes|no)$/.test(want)?{}:null}); let got=u.do, list=[];
  if(u.do==='find'){const r=await search(u); list=r.list; got=u.tool+' '+JSON.stringify(u.args)+(r.loose?' LOOSE':'')+(r.near?' NEAR':'')+` -> ${list.length}: ${list.slice(0,3).map(x=>x.date+(x.song?'/'+x.song:'')).join(', ')}`;}
  const [k,...w]=want.split(' '), v=w.join(' ');
  const pass=!want||({date:()=>list[0]?.date===v&&list.length===1,song:()=>u.song===v&&list.length>0,longest:()=>u.tool==='longest_versions'&&u.song===v,mood:()=>u.tool==='match_show'&&list.length>0&&(!v||list[0].date.startsWith(v)),random:()=>u.tool==='random_show',place:()=>list.length>0&&list.every(x=>x.date.startsWith(v)),hey:()=>u.do==='hello',skip:()=>understand(says,{paused:true}).do==='skip',back:()=>understand(says,{paused:true}).do==='back',what:()=>understand(says,{paused:true}).do==='what'}[k]||(()=>u.do===k))();
  if(want){n++;ok+=pass;} console.log(pass?'ok  ':'MISS',id,says,'|',got);
  if(u.do==='chat'&&extra.length){const t=Date.now();for await(const s of answer(says)) console.log('      >',s,Date.now()-t,'ms');}
}
if(n) console.log(`${ok} of ${n}`);
process.exit(ok===n?0:1);
