import {json,CORS,load,norm} from '../_lib.js';
import {need,brief,tracksOf,Bad} from '../mcp.js';
import {entries} from '../_today.js';
// GET /api/embed?date=1977-05-08&song=Morning Dew — what /player needs: the night and its tracks. date=today is the daily feed's pick.
// Apart from /api/setlist so that a page view on somebody's blog is never counted as an AI lookup.
export const onRequestOptions=()=>new Response(null,{status:204,headers:CORS});
export async function onRequestGet({request,env}){
  const p=new URL(request.url).searchParams, song=norm((p.get('song')||'').slice(0,100)); let date=(p.get('date')||'').slice(0,20), s;
  try{
    const today=date==='today'; if(today) date=(await entries(env,request.url))[0].date;
    const d=await load(env,request.url); s=brief(d,need(d,date));
    const tracks=await tracksOf(d.shows[date].id,env,request.url);
    const is=f=>song?tracks.findIndex(f):-1; let start=is(t=>t.name.split('>').some(x=>norm(x)===song)); if(start<0) start=is(t=>norm(t.name).includes(song));
    if(start>0) s.play_url+=`&track=${start+1}`;
    return json({...s,tracks,start:Math.max(start,0)},200,{'Cache-Control':`public, max-age=${today?900:3600}`,'X-Robots-Tag':'noindex'});
  }catch(e){
    if(e instanceof Bad) return json({error:e.message},404);
    console.error('embed',e&&e.message);
    return s?json({...s,tracks:[],start:0},200,{'Cache-Control':'no-store'}):json({error:'The player is unavailable right now.'},503);
  }
}
