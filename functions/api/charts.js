import {json,load,charts,CORS} from '../_lib.js';
// GET /api/charts?days=7 — what people are listening to. Free and public.
export const onRequestOptions=()=>new Response(null,{status:204,headers:CORS});
export async function onRequestGet({request,env,waitUntil}){
  const u=new URL(request.url);
  const days=Math.min(90,Math.max(1,parseInt(u.searchParams.get('days'),10)||7));
  const key=new Request(`${u.origin}/api/charts?days=${days}`), hit=await caches.default.match(key);
  if(hit) return hit;
  try{
    const c=await charts(env,await load(env,request.url),days);
    if(!c) return json({error:'The play counter is not switched on yet.'},503);
    const r=json(c,200,{'Cache-Control':'public, max-age=300'});
    waitUntil(caches.default.put(key,r.clone()));
    return r;
  }catch(e){console.error('charts',e&&e.message);return json({error:'Charts are unavailable right now.'},503);}
}
