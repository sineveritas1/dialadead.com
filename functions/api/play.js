import {CORS,load,bump,knownSongs} from '../_lib.js';
// POST {d:'1977-05-08', s:'Morning Dew', e:'play'|'done', n:1 (first song of this show), v:'web'|'chat'|'embed'}
// Sent as text/plain by sendBeacon. Always answers 204: the player never waits on it.
export const onRequestOptions=()=>new Response(null,{status:204,headers:CORS});
export async function onRequestPost({request,env}){
  const ok=new Response(null,{status:204,headers:CORS});
  try{
    if(!env.DB||/bot|crawl|spider|headless/i.test(request.headers.get('User-Agent')||'')) return ok;
    const body=await request.text(); if(body.length>500) return ok;
    const p=JSON.parse(body), d=await load(env,request.url);
    if(!p||typeof p.d!=='string'||!Object.hasOwn(d.shows,p.d)) return ok;
    const done=p.e==='done', rows=knownSongs(d,p.d,p.s);
    if(p.n===1&&!done) rows.push('');
    if(rows.length) await bump(env,p.d,rows,p.v==='chat'||p.v==='embed'?p.v:'web',done);
  }catch(e){console.error('play',e&&e.message);}
  return ok;
}
