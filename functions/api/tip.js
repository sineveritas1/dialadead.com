import {CORS} from '../_lib.js';
import {tip} from '../_x402.js';
// GET /api/tip?amount=0.10|1|5 — optional tip over x402. See _x402.js.
export async function onRequest({request,env}){
  if(request.method==='OPTIONS') return new Response(null,{status:204,headers:CORS});
  if(request.method!=='GET'&&request.method!=='HEAD') return new Response(null,{status:405,headers:{...CORS,Allow:'GET, HEAD, OPTIONS'}});
  return tip(request,env);
}
