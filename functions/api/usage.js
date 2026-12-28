import {json,usage,CORS} from '../_lib.js';
// GET /api/usage?days=30 — how often each MCP tool is used. Totals only: nothing about who asked, or what for.
export const onRequestOptions=()=>new Response(null,{status:204,headers:CORS});
export async function onRequestGet({request,env}){
  const days=Math.min(90,Math.max(1,parseInt(new URL(request.url).searchParams.get('days'),10)||30));
  try{const u=await usage(env,days);return u?json(u,200,{'Cache-Control':'public, max-age=300'}):json({error:'The counter is not switched on yet.'},503);}
  catch(e){console.error('usage',e&&e.message);return json({error:'Usage is unavailable right now.'},503);}
}
