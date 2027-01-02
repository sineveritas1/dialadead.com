import {talk} from './_eras.js';
// Plain words in, one of our lookups out: "every Dark Star at Winterland" -> dead_connections.
// Pattern matching, not a language model: free to run, and the same words always get the same lookup.
// Used by /a2a. Returns [tool, arguments], or null when there is nothing to go on.
const key=s=>String(s||'').toLowerCase().replace(/['’`.]/g,'').replace(/[^a-z0-9]+/g,' ').trim();
const MON='january february march april may june july august september october november december'.split(' ');
const M=MON.map(m=>m.length>4?`${m}|${m.slice(0,3)}`:m).join('|')+'|sept', p2=n=>String(n).padStart(2,'0');
const mon=w=>p2(MON.findIndex(m=>m.startsWith(w.toLowerCase().slice(0,3)))+1);
// Titles that are also everyday words count only right after "play", "every", "longest" and the like.
const PLAIN=new Set(['space','drums','jam','deal','loser','rain','wave','sing','reprise','caution','passenger','fire','big river','two','money','heaven','the seven','the eleven','the main ten','the other one','feedback','happiness','tomorrow','dear','music','friend','goodbye']);
const titles=new WeakMap();
function songIn(d,k){
  if(!titles.has(d)) titles.set(d,[...d.songs.keys()].map(n=>[key(n),n]).sort((a,b)=>b[0].length-a[0].length));
  for(const [t,n] of titles.get(d)){
    let at=(' '+k+' ').indexOf(' '+t+' '), w=t; if(at<0){w=t+'s';at=(' '+k+' ').indexOf(' '+w+' ');} if(at<0) continue;
    if(PLAIN.has(t)&&!(k===t||/(?:play|hear|every|all|longest|best|version of|versions of|a|an|song|called) $/.test((' '+k+' ').slice(0,at+1)))) continue;
    return {name:n,rest:(' '+k+' ').replace(' '+w+' ',' ').trim()};
  }
  return null;
}
const FILL=/\b(?:please|can|could|would|you|me|i|id|like|want|to|the|a|an|some|grateful|dead|deads|they|band|did|do|does|was|were|is|are|play|played|playing|put|on|hear|listen|stream|start|starting|with|show|shows|concert|concerts|find|list|give|tell|get|search|for|from|at|in|of|and|any|every|all|version|versions|performance|performances|song|songs|setlist|set|tracks|tracklist|track|what|which|when|where|how|many|times|time|there|have|had|see|night|nights|best|good|great|recording|tape|then|it|that|this|dates|date|era|years|during|music|about|order|something|story|by|one|each|ever|first|last|happened|who)\b/g;
const strip=s=>s.replace(/wall of sound/g,'wallofsound').replace(FILL,' ').replace(/wallofsound/g,'wall of sound').replace(/\s+/g,' ').trim();
const trim=s=>s.replace(/^(?:the (?=grateful dead$)|a |an )/i,'').replace(/^[\s"“'‘,]+|[\s"”'’,.?!]+$/g,'').replace(/\s+(?:in the grateful dead world|on tape|have|both)$/i,'').trim();

export function route(text,d){
  let q=String(text||'').slice(0,500).replace(/[’`]/g,"'").replace(/\s+/g,' ').trim(); if(!q) return null;
  q=q.replace(/^(?:(?:hi|hello|hey|please|ok|okay)\b[ ,!.]*)+/i,'').replace(/^(?:use|ask) dial.?a.?dead to /i,'');
  // Dates in words become YYYY-MM-DD, or MM-DD without a year.
  let date='', md='';
  const D=[[new RegExp(`\\b(${M})\\.? (\\d{1,2})(?:st|nd|rd|th)?,? (?:of )?((?:19)?[6-9]\\d)\\b`,'i'),m=>[m[3],mon(m[1]),m[2]]],[new RegExp(`\\b(\\d{1,2})(?:st|nd|rd|th)? (?:of )?(${M})\\.?,? ((?:19)?[6-9]\\d)\\b`,'i'),m=>[m[3],mon(m[2]),m[1]]],
    [/\b(19\d\d)-(\d{1,2})-(\d{1,2})\b/,m=>[m[1],m[2],m[3]]],[/\b(\d{1,2})[/.-](\d{1,2})[/.-]((?:19)?\d\d)\b/,m=>[m[3],m[1],m[2]]]];
  let bare=q;
  for(const [re,f] of D){const m=q.match(re);if(m){const [y,mo,x]=f(m);date=`19${String(y).slice(-2)}-${p2(+mo)}-${p2(+x)}`;bare=q.replace(re,' ');break;}}
  if(!date){const m=q.match(new RegExp(`\\b(${M})\\.? (\\d{1,2})(?:st|nd|rd|th)?\\b(?! ?\\d)`,'i'))||q.match(new RegExp(`\\b(\\d{1,2})(?:st|nd|rd|th)? (?:of )?(${M})\\b`,'i'));
    if(m){const w=/^\d/.test(m[1])?[m[2],m[1]]:[m[1],m[2]];md=`${mon(w[0])}-${p2(+w[1])}`;bare=q.replace(m[0],' ');}}
  const l=q.toLowerCase(), k=key(bare), hit=songIn(d,k), song=hit&&hit.name, rest=strip(hit?hit.rest:k);
  const year=(bare.match(/\b(19[6-9]\d)\b/)||bare.match(/(?:^|\s)'([6-9]\d)\b(?!s)/)||[])[1], yr=year&&+(year.length===2?'19'+year:year);
  const wants=/\b(?:play(?! (?:at|in|on|there|with)\b)|put on|listen|hear|stream|queue)\b/.test(l)&&!/\b(?:did|does|do) (?:they|the (?:grateful )?dead|the band|he|she|\w+) (?:\w+ )?play\b/.test(l);
  const topical=/^(?:who|why|how (?:did|does|do|was|were|is)|what (?:is|was|were|are|does)|tell me|explain|describe|history)\b/.test(l);

  // Questions across every show, from the open tables
  if(/\b(?:most alike|most similar|closest (?:pair|nights|shows|match)|twins?)\b/.test(l)&&!date&&!song&&!/\d/.test(l)) return ['dead_data',{table:'closest_nights'}];
  if(/\b(?:longest|shortest) (?:shows?|nights?|concerts?)\b/.test(l)&&!song) return ['dead_data',{table:'feel',sort:'minutes',order:/shortest/.test(l)?'low':'high',...(yr?{year:yr}:{})}];
  if(/\b(?:data ?sets?|data tables?|csv|open data|downloads?)\b/.test(l)&&!song&&!date) return ['dead_data',{}];

  // How a night felt, and nights by feel
  let f=/\b(?:feels?|felt|vibe|mood|orb)\b/.test(l)&&!song&&strip(k.replace(/\b(?:how|feels?|feeling|felt|vibe|mood|orb|like|look)\b/g,' '));
  if(f!==false&&(date||f)&&!/\b(?:songs?|music|band)\b/.test(l)) return ['feel_show',date?{date}:{query:f}];
  f=q.match(/\b(?:(?:shows?|nights?|concerts?)(?: that (?:feel|felt|are|were))?|anything|something|more|most) (?:like|similar to|close to) (.+)$/i)||q.match(/\bsimilar to (.+)$/i);
  if(f&&!song&&(date||/\d/.test(f[1]))) return ['match_show',{like:date||trim(f[1])}];
  if(!song&&!date&&!topical&&/\b(?:nights?|shows?|concerts?)\b/.test(l)){
    const t={}; let r=' '+k+' '; const see=(re,n,v)=>{if(re.test(r)){t[n]=v;r=r.replace(re,' ');}};
    see(/\b(?:big|huge|major|long awaited)? ?(?:comebacks?|bust ?outs?|breakouts?)\b/g,'comeback','big');
    see(/\b(?:long|stretched out|jammy|jammed out) (?:songs?|jams?|versions?)\b|\bjammy\b/g,'songs','long'); see(/\b(?:short|tight) songs?\b/g,'songs','short');
    see(/\b(?:segues?|(?:ran|run|running|flow(?:s|ed|ing)?|strung) (?:in)?to(?:gether)?(?: each other)?)\b/g,'flow','together');
    see(/\blong(?= (?:\w+ )?(?:nights?|shows?|concerts?)\b)/g,'show','long'); see(/\bshort(?= (?:\w+ )?(?:nights?|shows?|concerts?)\b)/g,'show','short');
    see(/\bjerry(?: heavy)?(?= (?:nights?|shows?|concerts?)\b)/g,'singer','jerry'); see(/\bbob(?:by)?(?: heavy)?(?= (?:nights?|shows?|concerts?)\b)/g,'singer','bobby');
    if(Object.keys(t).length){const q2=strip(r.replace(/\b(?:where|or|but|lots|lot|into|hit)\b/g,' '));return ['match_show',{...t,...(q2?{query:q2}:{})}];}
  }

  // Two things and what ties them
  let m=q.match(/\bconnects? (?!to\b)(.+?) (?:and|with|to) (.+)$/i)||q.match(/\b(?:connections?|links?|relationship) between (.+?) and (.+)$/i)||q.match(/\bhow (?:does|do|is|are|was|were) (.+?) (?:connect(?:ed)?|relate[ds]?|link(?:ed)?|tie[ds]?) (?:to|with) (.+)$/i)||q.match(/\bwhat (?:do|does|did) (.+?) and (.+?) (?:share|have in common)\b/i);
  if(m) return ['dead_connections',{topic:trim(m[1]),to:trim(m[2])}];
  m=q.match(/\bwhat (?:is|was|are) (.+?) (?:connected|linked|related|tied) (?:to|with)\b/i)||q.match(/\bconnections? (?:to|for|of) (.+)$/i)||q.match(/\bconnected to (.+)$/i);
  if(m) return ['dead_connections',{topic:trim(m[1])}];
  if(/\blongest\b/.test(l)&&(song||/\b(?:jams?|versions?|songs?|performances?)\b/.test(l))) return ['longest_versions',song?{song}:{}];
  if(/\b(?:listening to|most.played|trending|popular|listening chart|charts?)\b/.test(l)&&!song) return ['listening_chart',{}];
  if(!date&&(md||/\b(?:on this day|this day in|today'?s?|anniversar(?:y|ies))\b/.test(l))) return ['on_this_day',md?{month_day:md}:{}];
  if(/\b(?:random|surprise me)\b/.test(l)&&!song&&!wants) return ['random_show',yr?{year:yr}:{}];
  if(/\b(?:setlist|set list|track ?list|what (?:songs )?did (?:they|the (?:grateful )?dead|the band) play|songs (?:were )?played)\b/.test(l)&&!song){
    if(date) return ['get_setlist',{date}];
    if(rest) return ['find_show',{query:bare.replace(/[?!"“”]/g,' ').replace(/\b(?:what|songs?|did|play(?:ed)?|setlist|set list|track ?list|give|me|get|was|were|for|they|band)\b/gi,' ')}];
  }
  if(song&&!date&&!/\b(?:versions|how many|times did)\b/.test(l)){
    if(!wants&&/\b(?:first|last|debut(?:ed)?)\b/.test(l)) return ['dead_history',{query:song}];
    if(topical||/^what\b/.test(l)&&!wants) return ['dead_history',{query:q.slice(0,200)}];
  }
  if(!song&&!date&&rest&&/^(?:did|have|has|when did|how (?:many times|often) did) (?:they|the (?:grateful )?dead|the band)\b.*\bplay/.test(l)) return ['find_show',{query:rest}];
  // A song and a place, a time or both
  if(song&&!topical||song&&/\b(?:versions?|how many times|times did)\b/.test(l)){
    const t=talk(rest), when=/^(?:(?:19)?[6-9]0s?|early|late|mid|19[6-9]\d|[6-9]\d|spring|summer|fall|autumn|winter|tour| )*$/.test(t.rest), all=/\b(?:every|all|versions|performances|how many|through the years|over the years)\b/.test(l);
    if(!all&&wants) return ['play_show',{...(date?{date}:rest&&!/^random$/.test(rest)?{query:rest}:{}),song}];
    if(date) return ['play_show',{date,song}];
    if(!when) return ['dead_connections',{topic:song,to:rest}];
    if(!rest) return wants?['every_version',{song}]:['search_song',{song}];
    if(yr&&rest.replace(/\D/g,'')===rest) return wants?['every_version',{song,era:String(yr)}]:['search_song',{song,year:yr}];
    return ['every_version',{song,era:rest.replace(/^(?:19)?([6-9]0)s$/,'19$1s')}];
  }
  if(date) return wants?['play_show',{date}]:['get_setlist',{date}];
  if(wants) return ['play_show',/\b(?:random|surprise|anything|something|whatever)\b/.test(l)&&!talk(rest).ranges.length&&!yr?{}:rest?{query:rest}:{}];
  if(/\b(?:shows?|concerts?|gigs?|nights?|find|list)\b/.test(l)&&!topical&&rest) return ['find_show',{query:rest}];
  if(topical||/\?$/.test(q)) return ['dead_history',{query:q.slice(0,200)}];
  return rest||song?['guess',{query:rest,said:q.slice(0,200)}]:null;
}
