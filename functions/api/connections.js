import {SITE,json,CORS,load} from '../_lib.js';
import {connect} from '../_connect.js';
// GET /api/connections?topic=Dark Star&to=Winterland — the MCP dead_connections answer over plain HTTP.
export const onRequestOptions=()=>new Response(null,{status:204,headers:CORS});
export async function onRequestGet({request,env}){
  const p=new URL(request.url).searchParams, q=k=>(p.get(k)||'').trim().slice(0,100), topic=q('topic');
  if(!topic) return json({error:'Add a topic, e.g. /api/connections?topic=Dark Star&to=Winterland'},400);
  try{
    const d=await load(env,request.url), n=Math.min(200,Math.max(1,parseInt(p.get('limit'),10)||50));
    const c=await connect(env,request.url,d,topic,q('to'),n,k=>({date:k,venue:d.shows[k].venue||'',city:d.shows[k].city||'',play_url:`${SITE}/?date=${k}`,page_url:`${SITE}/show/${k}`}));
    return c.missing?json({error:`Nothing matches "${c.missing}".`},404):json(c,200,{'Cache-Control':'public, max-age=3600','X-Robots-Tag':'noindex'});
  }catch(e){console.error('connections',e&&e.message);return json({error:'Connections are unavailable right now.'},503);}
}
