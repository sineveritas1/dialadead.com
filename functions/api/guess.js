import {SITE,json,CORS,norm} from '../_lib.js';
// GET /api/guess — one night, one song at a time. ?night=812&heard=4 says what has been played; add &guess=Dark Star to see what came next.
// Stateless: nothing is stored. The date is left out until the night is over, unless the caller picked the night by date.
const files={};
const file=(env,url,p)=>files[p]||(files[p]=env.ASSETS.fetch(new Request(new URL('/guess/'+p+'.json',url))).then(r=>{if(!r.ok) throw Error(p+' '+r.status);return r.json();}).catch(e=>{delete files[p];throw e;}));
const pct=n=>n/10, oneIn=b=>b<3.3?+(2**b).toFixed(1):Math.round(2**b);
export const onRequestOptions=()=>new Response(null,{status:204,headers:CORS});
export async function onRequestGet({request,env}){
  const p=new URL(request.url).searchParams, q=k=>(p.get(k)||'').trim().slice(0,100), date=q('date'), H={'Cache-Control':'no-store','X-Robots-Tag':'noindex'};
  try{
    const ix=await file(env,request.url,'index'), total=ix.nights;let id=q('night');
    if(id&&!(/^\d{1,5}$/.test(id)&&+id>=1&&+id<=total)) return json({error:`night is a number from 1 to ${total}. Leave it out for a random one.`},400);
    if(date&&!/^\d{4}-\d{2}-\d{2}$/.test(date)) return json({error:'date looks like 1977-05-08.'},400);
    id=+id||1+Math.floor(Math.random()*total);
    const y=date?date.slice(0,4):Object.keys(ix.years).find(k=>id<ix.years[k][0]+ix.years[k][1]), Y=ix.years[y]&&await file(env,request.url,y), N=Y&&Y.nights.find(n=>date?n.date===date:n.id===id);
    if(!N) return json({error:'That night is not in the game: it needs a tape, one show that day and a full setlist.'},404);
    const S=N.sets.flatMap(([set,r])=>r.map(x=>({set,song:Y.songs[x[0]],into:!!x[1],bits:x[2]/10,best:x[3].map((i,k)=>({song:Y.songs[i],percent:pct(x[4][k])}))}))), heard=q('heard')||'0';
    if(!/^\d{1,3}$/.test(heard)||+heard>S.length) return json({error:`heard is how many songs have been played so far, 0 to ${S.length}.`},400);
    const n=+heard, who=date?'date='+date:'night='+N.id, step=(k,g)=>`${SITE}/api/guess?${who}&heard=${k}${g?'&guess=':''}`, list=k=>S.slice(0,k).map(({set,song,into})=>({set,song,...(into?{goes_into_next:true}:{})})), guess=q('guess');
    const over=()=>({over:true,date:N.date,venue:N.venue,city:N.city,songs:list(S.length),average_surprise_bits:+(S.reduce((a,s)=>a+s.bits,0)/S.length).toFixed(2),usual_for_the_year:ix.by_year[y]??null,biggest_surprise:S.reduce((a,s)=>s.bits>a.bits?s:a).song,play_url:`${SITE}/?date=${N.date}`,page_url:`${SITE}/show/${N.date}`});
    const base={night:N.id,year:+y,...(date?{date,venue:N.venue,city:N.city}:{})};
    if(n===S.length) return json({...base,...over()},200,H);
    if(!guess) return json({...base,songs_tonight:S.length,heard:list(n),now:{song_number:n+1,set:S[n].set,opens_the_set:!n||S[n-1].set!==S[n].set},answer_url:step(n,1),about:'Add your guess to answer_url. The answer shows the song, the odds a simple count gave it, and the next step.'},200,H);
    const s=S[n], g=norm(guess), same=x=>norm(x)===g, r=s.best.findIndex(b=>same(b.song));
    return json({...base,song_number:n+1,your_guess:guess,played:s.song,set:s.set,right:same(s.song),surprise:{bits:s.bits,one_in:oneIn(s.bits)},your_guess_had:r<0?'less than its five likeliest':`${s.best[r].percent} percent`,model:{right:s.best[0].song===s.song,likeliest:s.best},
      next_url:step(n+1),next_answer_url:n+1<S.length?step(n+1,1):null},200,H);
  }catch(e){console.error('guess',e&&e.message);return json({error:'The game is unavailable right now.'},503,H);}
}
