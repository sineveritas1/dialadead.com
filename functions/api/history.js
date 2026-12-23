import {json,CORS} from '../_lib.js';
import {searchHistory,essaysAbout,READING} from '../_history.js';
// GET /api/history?q=Wall of Sound — the MCP dead_history answer for anything that speaks plain HTTP.
export const onRequestOptions=()=>new Response(null,{status:204,headers:CORS});
export async function onRequestGet({request,env}){
  const q=(new URL(request.url).searchParams.get('q')||'').trim().slice(0,200);
  if(!q) return json({error:'Add a topic, e.g. /api/history?q=Wall of Sound'},400);
  try{
    return json({query:q,articles:await searchHistory(env,request.url,q),essays:await essaysAbout(env,request.url,q),more_reading:READING},200,{'Cache-Control':'public, max-age=3600','X-Robots-Tag':'noindex'});
  }catch(e){console.error('history',e&&e.message);return json({error:'History is unavailable right now.'},503);}
}
