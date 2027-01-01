import {SITE,json,CORS,load} from '../_lib.js';
import {need,brief,Bad} from '../mcp.js';
// GET /api/oembed?url=https://dialadead.com/show/1977-05-08 — oEmbed 1.0 (https://oembed.com), so a pasted show link can become a player.
export const onRequestOptions=()=>new Response(null,{status:204,headers:CORS});
const px=(v,lo,max)=>v&&+v>0?Math.max(lo,Math.min(max,Math.floor(+v))):max;
export async function onRequestGet({request,env}){
  const p=new URL(request.url).searchParams; let u;
  if((p.get('format')||'json')!=='json') return json({error:'Only format=json is available.'},501);
  try{u=new URL(p.get('url')||'');}catch{return json({error:'Add a show link, e.g. ?url=https://dialadead.com/show/1977-05-08'},400);}
  const date=(u.pathname.match(/^\/show\/(\d{4}-\d{2}-\d{2})\/?$/)||[])[1]||(['/','/player'].includes(u.pathname)&&u.searchParams.get('date'));
  if(!/^(www\.)?dialadead\.com$/.test(u.hostname)||!date) return json({error:'Only dialadead.com show links can be embedded.'},404);
  try{
    const d=await load(env,request.url), s=brief(d,need(d,date)), width=px(p.get('maxwidth'),240,640), height=px(p.get('maxheight'),190,460);
    const [y,m,dd]=date.split('-'), title=`Grateful Dead ${+m}/${+dd}/${y.slice(2)}${s.venue?`, ${s.venue}`:''}`;
    return json({version:'1.0',type:'rich',title,provider_name:'Dial-A-Dead',provider_url:SITE,cache_age:86400,width,height,
      html:`<iframe src="${SITE}/player?date=${date}" width="${width}" height="${height}" style="border:0;max-width:100%" loading="lazy" allow="autoplay" title="Grateful Dead player"></iframe>`},200,{'Cache-Control':'public, max-age=86400','X-Robots-Tag':'noindex'});
  }catch(e){
    if(e instanceof Bad) return json({error:e.message},404);
    console.error('oembed',e&&e.message);return json({error:'Unavailable right now.'},503);
  }
}
