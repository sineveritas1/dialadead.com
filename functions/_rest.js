import {json,CORS} from './_lib.js';
import {call,Bad} from './mcp.js';
// The MCP lookups over plain HTTP, for apps that don't speak MCP: same code, same answers.
// args(p) turns the query string into the tool's arguments, or returns a message saying what is missing.
export const options=()=>new Response(null,{status:204,headers:CORS});
export const rest=(tool,args)=>async ctx=>{
  const p=new URL(ctx.request.url).searchParams, a=args(k=>(p.get(k)||'').trim().slice(0,100));
  if(typeof a==='string') return json({error:a},400);
  try{
    const r=(await call(tool,a,ctx)).structuredContent;
    return json(r,200,{'Cache-Control':r.notice?'no-store':'public, max-age=3600','X-Robots-Tag':'noindex'});
  }catch(e){
    if(e instanceof Bad) return json({error:e.message},404);
    console.error(tool,e&&e.message);return json({error:'This lookup is unavailable right now.'},503);
  }
};
