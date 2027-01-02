import {serve,INFO} from '../mcp.js';
import {answer} from '../a2a.js';
// Lean MCP: https://dialadead.com/mcp/lean. The same lookups as /mcp behind two plain-words tools and short text answers,
// for agents that count every token. /mcp is the main server; this is an extra. No player, prompts or output schemas.
// Requests are matched by functions/_ask.js (patterns, no language model). Counted in the tool tally as "lean:<tool>".
const tool=(name,title,description,request,required)=>({name,title,description,
  inputSchema:{type:'object',properties:{request:{type:'string',maxLength:300,description:request}},required,additionalProperties:false},
  annotations:{readOnlyHint:true,destructiveHint:false,openWorldHint:false}});
const LEAN={
  info:{name:'dial-a-dead-lean',title:'Dial-A-Dead Lean',version:INFO.version,websiteUrl:INFO.websiteUrl+'/agents'},
  instructions:'Grateful Dead concerts, 1965-1995: play_dead for music, ask_dead for facts. Both take plain words. Give the person the links that come back, and name the source of any history.',
  tools:[
    tool('ask_dead','Ask about the Grateful Dead',
      'Look up the Grateful Dead\'s live years, 1965-1995, in plain words: shows by date, venue or tour, a night\'s setlist, every or the longest performances of a song, band history, what connects two people, songs or rooms, or how a night felt and which nights felt like it. Returns short text with links and sources; long lists are cut and give the full count. It matches patterns, so make one request at a time and name the song, place or date. If nothing fits, it says what works. To hear music, use play_dead.',
      'e.g. "setlist for 5/8/77", "every Dark Star at Winterland", "who was Pigpen?"',['request']),
    tool('play_dead','Play the Grateful Dead',
      'Get a link that plays live Grateful Dead music free in the browser: a night, a song from a tour, or every version of a song in a row. If several nights match, it picks one at random; with no request, any show. For facts or a list to choose from, use ask_dead.',
      'e.g. "Cornell 77", "a Dark Star from Europe 72", "every Althea"',[])],
  async run(name,a,ctx){
    let q=String(a.request||'').slice(0,300).trim(); const play=name==='play_dead';
    if(play&&!/^(?:play|put on|hear|listen)\b/i.test(q)) q='play '+(q||'anything');
    const r=q?await answer([{text:q}],ctx,'lean'):{};
    return {content:[{type:'text',text:r.tool?slim(r):HELP}],...(r.failed?{isError:true}:{})};
  }
};
const HELP='Nothing matched. Name one song, place, date or person, e.g. "setlist for 5/8/77", "shows at Red Rocks", "longest Dark Star", "who was Pigpen?", "what connects Pigpen and the Fillmore East?"';
// Whole sentences or whole lines only, so nothing ends mid-word.
const cut=(t,n)=>t.length<=n?t:t.slice(0,Math.max(t.lastIndexOf('. ',n)+1,t.lastIndexOf('\n',n),1)).trim()+' …';
function slim({text,data:d,tool}){
  if(!d) return text;
  if(tool==='get_setlist') return text.split('\n').filter(l=>!/^(?:\d+\. .* https:\/\/archive\.org\/|Tracks on the recording:|Read about this show:)/.test(l)||(!d.setlist&&/^\d+\. /.test(l))).map(l=>l.replace(/ https:\/\/archive\.org\/\S+$/,'')).join('\n');
  if(tool==='dead_history'){
    const a=d.articles[0], e=d.essays[0]; if(!a) return text;
    return [`${a.title}: ${cut(a.text,1100)}`,`Source: ${a.source}, ${a.url} (${a.license}, excerpt)`,a.page?`More, with the shows linked: ${a.page}`:'',
      d.song?`${d.song.name}: ${d.song.shows_in_index} shows on tape, ${d.song.first_in_index} to ${d.song.last_in_index}. ${d.song.song_page}`:'',e?`Essay: "${e.title}" (${e.site}) ${e.url}`:''].filter(Boolean).join('\n');
  }
  if(tool==='dead_connections'&&d.title) return [`${d.title} (${d.kind}). ${cut(d.about||'',500)}`,d.source?`Source: ${d.source.site}, ${d.source.url} (${d.source.license}, excerpt)`:'',`${d.nights_total} night${d.nights_total===1?'':'s'} ${d.nights_are||''}`.trim()+'.',
    d.related.length?'Connected: '+d.related.slice(0,8).map(x=>x.title).join(', '):'',`Page: ${d.url}`].filter(Boolean).join('\n');
  return text;
}
export const onRequest=ctx=>serve(ctx,LEAN);
