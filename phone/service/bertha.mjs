// Bertha's head: what did the caller mean, which show fits, and what to say about it.
// Most requests never touch a language model: the site's own plain-words router (functions/_ask.js) and the MCP tools
// answer them in a few milliseconds, for any number of callers. The model is only for open conversation, and it may
// only use facts the tools returned.
import {index,REPO} from './local.mjs';
import {KNOWN} from './known.mjs';
import {readFileSync} from 'node:fs';
const {route}=await import('file://'+REPO+'/functions/_ask.js');
const {norm}=await import('file://'+REPO+'/functions/_lib.js');
const SVC=`http://127.0.0.1:${+process.env.DAD_PORT||8090}`, LLM=process.env.DAD_LLM_URL||'', MODEL=process.env.DAD_LLM_MODEL||'qwen2.5:1.5b';
const d=await index();

export async function mcp(name,args){
  const r=await fetch(SVC+'/mcp',{method:'POST',body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name,arguments:args}}),signal:AbortSignal.timeout(15000)});
  const j=await r.json(); if(j.error) throw new Error(j.error.message); return {text:j.result.content?.[0]?.text||'',bad:!!j.result.isError,...(j.result.structuredContent||{})};
}

// ── Words to numbers, and the ways a recognizer writes a year ──
const ONES='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' ');
const TENS={twenty:20,thirty:30,forty:40,fifty:50,sixty:60,seventy:70,eighty:80,ninety:90};
const ORD={first:1,second:2,third:3,fourth:4,fifth:5,sixth:6,seventh:7,eighth:8,ninth:9,tenth:10,eleventh:11,twelfth:12,thirteenth:13,fourteenth:14,fifteenth:15,sixteenth:16,seventeenth:17,eighteenth:18,nineteenth:19,twentieth:20,thirtieth:30};
const MONTH='january|february|march|april|may|june|july|august|september|october|november|december';
const num=w=>w in TENS?TENS[w]:w in ORD?ORD[w]:ONES.indexOf(w);
export function tidyWords(text){
  let s=' '+String(text||'').toLowerCase().replace(/[’`]/g,"'").replace(/[?!.;:"]+(?=\s|$)/g,' ').replace(/,/g,' ').replace(/-/g,' ')+' ';
  const W=Object.keys({...TENS,...ORD}).concat(ONES.slice(1)).join('|'), T=Object.keys(TENS).join('|'), U=ONES.slice(1,10).join('|'), O=Object.keys(ORD).join('|');
  s=s.replace(new RegExp(`\\bnineteen (${T})(?: (${U}))?\\b`,'g'),(m,a,b)=>'19'+(num(a)+(b?num(b):0)));
  s=s.replace(new RegExp(`\\b(${MONTH}) (?:the )?(?:(twenty|thirty) )?(${W})\\b`,'g'),(m,a,t,b)=>`${a} ${(t?num(t):0)+num(b)}`);
  s=s.replace(new RegExp(`\\b(sixty|seventy|eighty|ninety)(?: (${U}))?\\b`,'g'),(m,a,b)=>String(num(a)+(b?num(b):0)));
  s=s.replace(new RegExp(`\\b(${MONTH}) (?:the )?(\\d{1,2})(?:st|nd|rd|th)?,? (?:of )?'?(6[5-9]|[78]\\d|9[0-5])\\b`,'g'),'$1 $2 19$3');
  s=s.replace(/\bnew year'?s(?: eve)?\b/g,'december 31').replace(/\bhalloween\b/g,'october 31');
  s=s.replace(/\beurope(?:'?s)? (?:'|19)?72\b/g,"europe '72").replace(/(^|[^\d'/.-])'?(6[5-9]|[78]\d|9[0-5])(?= )(?! (?:minutes?|songs?|degrees))/g,(m,a,y,at)=>/europe $/.test(s.slice(0,at+1))?m:a+'19'+y);
  // "Winterland december 31 1978" and "december 31 at winterland 1978" are both a date.
  s=s.replace(/\b(sixties|seventies|eighties|nineties)\b/g,m=>({s:'19'+(m[1]==='i'?6:7),e:'198',n:'199'})[m[0]]+'0s').replace(/\beurope(?:an)? tour\b(?! ?(?:of )?(?:19)?\d)/g,"europe '72");
  if(/\bveneta\b/.test(s)&&!/19[6-9]\d/.test(s)) s=s.replace(/\bveneta(?: oregon)?\b/,'august 27 1972');      // one night is what everybody means
  return s.replace(/\s+/g,' ').trim().replace(/\bmorning do\b/,'morning dew').replace(/\bpig ?pin\b/,'pigpen');
}

// ── A name close to one we know: "garlett begonias" is Scarlet Begonias ──
const words=s=>s.toLowerCase().replace(/['.]/g,'').replace(/[^a-z0-9]+/g,' ').trim();
const TITLES=[...d.songs.keys()].map(n=>[words(n),n]).filter(([w])=>w.length>4), titleSet=new Map(TITLES);
const PLAINLY=new Set(['deal','loser','rain','jam','space','drums','music','wave','sing','feedback','tomorrow','happiness','caution','passenger']);
const sound=w=>w.replace(/ph/g,'f').replace(/ck|q|c(?=[aou])/g,'k').replace(/[sc]h/g,'s').replace(/gh/g,'').replace(/(.)\1/g,'$1');
function apart(a,b){                                       // letters that differ
  let p=[...Array(b.length+1).keys()]; for(let i=1;i<=a.length;i++){const q=[i];for(let j=1;j<=b.length;j++) q[j]=Math.min(p[j]+1,q[j-1]+1,p[j-1]+(a[i-1]!==b[j-1]));p=q;} return p[b.length];
}
const PLACES=[...new Set(Object.values(d.shows).flatMap(s=>[s.city.split(',')[0],s.venue]))].map(n=>[words(n),n]).filter(([w])=>w.length>4);
export function closeTo(text,list=TITLES,least=.74){
  const w=words(text).split(' '); let best=null;
  for(const [t,n] of list){const k=t.split(' ').length, ts=sound(t);
    for(let size=Math.max(1,k-1);size<=k+1;size++) for(let i=0;i+size<=w.length;i++){
      const g=sound(w.slice(i,i+size).join(' ')); if(Math.abs(g.length-ts.length)>ts.length*.4) continue;
      const s=1-apart(g,ts)/Math.max(g.length,ts.length); if(s>=least&&(!best||s>best.s)) best={s,name:n,said:w.slice(i,i+size).join(' ')};}}
  return best;
}
const named=t=>{const k=' '+words(t)+' '; return TITLES.some(([w])=>!PLAINLY.has(w)&&k.includes(' '+w+' '));};

// ── What did they mean? ──
const CRISIS=/\b(?:(?:kill|hurt|harm|cut)(?:ing)? my ?self|suicid\w*|(?:want|going|ready) to die|end (?:it all|my life)|(?:don'?t|do not) want to (?:live|be alive|be here) ?(?:anymore)?|no reason to live|(?:i'?m|i am) (?:in danger|not safe)|(?:he|she|they|someone)(?:'s| is| are|'re) (?:going to |gonna |trying to )?(?:hurt|kill|hit)(?:ing)? me|over ?dos(?:e|ed|ing)|call 911|need (?:an ambulance|the police))\b/;
const YES=/^(?:(?:oh |um |uh |well |hell |heck |ok |okay )*)(?:yes|yeah|yep|yup|ya|sure|ok|okay|please|absolutely|definitely|perfect|play (?:it|that(?: one)?)|put (?:it|that(?: one)?) on|sounds? (?:good|great|perfect)|go (?:ahead|for it)|do it|let'?s (?:hear it|do it|go)|why not|right on|far out|of course|i'?ll take it|that(?:'s| is)? (?:one|it|works|good|great)|that'?ll do|uh huh|mm ?hmm|love it)\b/;
const NO=/^(?:(?:oh |um |uh |well |hmm )*)(?:no|nope|nah|not (?:that|this)(?: one)?|(?:something|anything) else|another(?: one)?|(?:a )?different(?: one| show| night)?|next(?: one)?|pass|i (?:don'?t|do not) (?:want|like) (?:that|it)(?: one)?|what else)\b/;
const EMPTY=/^(?:\s|please|thanks?|thank you|bertha|man|dude|that|this|it|one|on|then|now|sir|ma'?am|dear|hon|do you have|have you got|got|what|else|i|want|like|sounds?|good|great|cool|nice|ahead|go|play|lets?|let's|hear|not|no|yes|yeah|sure|ok|okay|for me|to|really|maybe|how about|try|give me|show|night)*$/;
const ABOUT=/^(?:who|when|where|why|how (?:did|does|do|was|were|is|many|old|long)|what (?:is|was|were|are|does|did|do|happened|year|kind)|what's|who's|did|does|was|were|is|are|tell me|explain|have you|do you)\b/;
export function understand(said,{offer=null,paused=false}={}){
  const t=tidyWords(said).replace(/^(?:(?:hi|hello|hey|so|um|uh|well|okay so|hey now)\b ?)+/,'').replace(/^(?:bertha\b ?)(?!$)/,''), is=re=>re.test(t);
  if(!t||/^(?:there|again)$/.test(t)) return /\b(?:hey|hi|hello)\b/i.test(said)?{do:'hello'}:{do:'unclear'};
  if(is(CRISIS)) return {do:'crisis'};
  if(is(/^bertha$/)) return /play/i.test(said)?look('bertha'):{do:'hello'};
  if(is(/^(?:good ?bye|bye(?: bye)?|see (?:you|ya)(?: later)?|good ?night|hang up|i'?m done|that'?s (?:all|it)(?: for (?:now|tonight|me))?|gotta go|i (?:have to|gotta|got to) go|i'?ve got to go|talk to you later)\b/)) return {do:'bye'};
  if(paused){
    if(is(/\b(?:keep (?:going|playing|it going)|resume|continue|go back to (?:it|the (?:music|show|song))|back to (?:it|the (?:music|show|song))|never ?mind|nothing|carry on|play on|unpause)\b/)) return {do:'resume'};
    if(is(/^(?:skip|next (?:song|track)|skip (?:it|this|ahead)(?: (?:one|song|track))?)$/)) return {do:'skip'};
    if(is(/^(?:go back|previous|back one|last song|play that again|again|start (?:it |that )?over)$/)) return {do:'back'};
    if(is(/^(?:what (?:is|was) (?:this|that)|what'?s (?:this|that|playing)|what (?:song|show|night|date) (?:is|was) (?:this|that|it)|what (?:am i|are we) (?:listening|hearing).*)$/)) return {do:'what'};
  }
  if(is(/\b(?:why (?:that|this|did you (?:pick|choose|offer))|what'?s (?:so )?(?:good|special|great) about (?:it|that|this)|tell me (?:more )?about (?:it|that one|this one|that show|this show|that night)|what makes (?:it|that|this)|is (?:it|that|this)(?: one)? (?:any )?good)\b/)&&(offer||paused)) return {do:'why'};
  if(offer||paused){
    const y=t.match(YES), n=t.match(NO), m=n||y;
    if(m){const rest=t.slice(m[0].length).trim(); if(!rest||EMPTY.test(rest)) return {do:n?'no':'yes'}; const r=understand(rest); return r.do==='find'||r.do==='chat'?r:{do:n?'no':'yes'};}
  }else if(t.match(YES)&&EMPTY.test(t.replace(YES,''))) return {do:'yes'};
  if(is(/\b(?:are you|is (?:this|that)|you) (?:jerry|garcia|bob|bobby|weir|phil|lesh|a real person|real|human|somebody)\b/)) return {do:/real|human|somebody/.test(t)?'who':'jerry'};
  if(is(/^(?:who (?:are you|is this|am i (?:talking|speaking) (?:to|with))|who'?s (?:this|bertha)|what are you|what'?s your name|are you (?:an? )?(?:ai|a i|robot|computer|machine|bot))\b/)) return {do:'who'};
  if(is(/\b(?:record(?:ed|ing)?|listening in|save) .*\b(?:call|this|me|conversation)|(?:this|call|line) (?:being )?record|being recorded\b/)&&!is(/\b(?:album|records?)\b/)) return {do:'record'};
  if(is(/\b(?:how much (?:is|does) (?:this|it)|does (?:this|it) cost|is (?:this|it) free|charge me)\b/)) return {do:'free'};
  if(is(/\b(?:where (?:does|do) (?:the|this|these|your|you get (?:the|these|your)) (?:music|tapes?|recordings?)|whose tapes)\b/)) return {do:'credit'};
  if(is(/\b(?:are you|is this) (?:with |run by |from |part of |connected to |affiliated with )?(?:the (?:band|dead|grateful dead)|official)\b/)) return {do:'fan'};
  if(is(/^(?:help|what can (?:you|i|we) (?:do|say|ask).*|how (?:does|do) (?:this|it|i use this|you) work.*|what do i (?:do|say)|how do i .*|options|menu|instructions)$/)) return {do:'help'};
  if(is(/^(?:thank you|thanks)(?: (?:so much|a lot|bertha|very much))*(?: that (?:was|is) .*)?$/)) return {do:'thanks'};
  if(is(/^(?:how are you|how(?:'s| is) it going|how you doing|what'?s up|how(?:'ve| have) you been)\b/)) return {do:'howareyou'};
  if(is(/^(?:do you (?:like|love|prefer)|what do you think|are you (?:a fan|into))\b/)) return {do:'music_only'};
  if(is(/^(?:repeat(?: that)?|say (?:that|it) again|what did you say|what was that|huh|what|pardon|sorry|come again|i didn'?t (?:catch|hear) (?:that|you))$/)) return {do:'again'};
  if(is(/^(?:can i |let me )?(?:talk|speak) to (?:a |an )?(?:real |actual )?(?:person|human|operator|somebody|someone)|^(?:a )?(?:real |actual )(?:person|human)|^operator\b/)) return {do:'who'};
  return look(t.replace(/^(?:(?:yes|yeah|no|nope|nah|ok|okay|sure|actually|but|and|or|maybe) )+/,'').replace(/^(?:do you (?:have|got)|have you got|you got|is there) /,'').replace(/ (?:instead|then|please)$/,''));
}
const find=(tool,args,more={})=>({do:'find',tool,args,...more});
const yearIn=t=>(t.match(/\b(19(?:6[5-9]|[78]\d|9[0-5]))\b/)||[])[1];
function look(t){
  const song=named(t), year=yearIn(t), full=new RegExp(`\\b(${MONTH}) \\d`).test(t);
  // A date in two places: "december 31 at winterland 1978"
  const m=t.match(new RegExp(`\\b(${MONTH}) (\\d{1,2})\\b(?! 19)`)); if(m&&year) t=t.replace(m[0],' ').replace(year,' ')+` ${m[0]} ${year}`;
  if(/\b(?:surprise me|random|dealer'?s choice|you (?:pick|choose|decide)|your (?:pick|choice|favou?rite)|whatever(?: you (?:want|like|think))?|anything(?: (?:good|you (?:like|want)|at all))?$|(?:i )?do(?:n't| not) (?:know|care)|something good|(?:play|put on|give me) (?:me )?(?:something|anything|some (?:music|tunes|dead|grateful dead)|a (?:good )?(?:show|one))(?: (?:good|great|nice|cool|for me|on))*$)/.test(t)&&!song&&!full) return find('random_show',year?{year:+year}:{});
  // Moods
  if(!song&&!full&&!ABOUT.test(t.replace(/^(?:do you have|have you got|got) /,''))){
    if(/\bblues\b/.test(t)) return find('find_show',{query:'pigpen',limit:25});
    const a={}, has=(re,o)=>{if(re.test(t)) Object.assign(a,o);};
    has(/\b(?:tight|short|punchy|upbeat|up ?tempo|rocking|rockin|rock(?:s)? out|high energy|energetic|dance|dancing|dancy|danceable|fast|quick|party|funky|lively)\b/,{songs:'short'});
    has(/\b(?:mellow|quiet|slow|gentle|pretty|sad|soft|calm|chill|relax(?:ed|ing)?|sleepy|tender|soulful|heartfelt|lonely|blue)\b/,{singer:'jerry'});
    has(/\b(?:spac(?:e)?y|spaced|space|jamm(?:y|ing|ed)|jams?|trippy|tripp(?:ed|ing)|weird|psychedelic|deep|exploratory|cosmic|out there|far out|stretched out|noodl\w+|wild|long songs?)\b/,{songs:'long',flow:'together'});
    has(/\blong (?:show|night|one|drive)\b/,{show:'long'}); has(/\bjerry\b/,{singer:'jerry'}); has(/\b(?:bob(?:by)?|weir)\b/,{singer:'bobby'});
    if(a.songs==='short'&&a.singer) delete a.songs;
    if(Object.keys(a).length){const era=/\b(?:pigpen|keith|brent|vince|europe '72|sixties|seventies|eighties|nineties|[6-9]0'?s)\b/.exec(t); return find('match_show',{...a,...(year?{query:year}:era?{query:era[0]}:{})},{mood:true});}
  }
  const r=route(t,d); if(!r) return {do:'unclear'};
  const [tool,a]=r;
  if(a.date) return find('date',{date:a.date},a.song?{song:a.song}:{});
  if(tool==='longest_versions') return a.song?find(tool,{song:a.song,limit:10},{song:a.song}):find('match_show',{songs:'long'});
  if(a.song||tool==='dead_connections'&&d.songs.has(a.topic)&&a.to) return find('song',{song:a.song||a.topic,where:String(a.to||a.query||a.era||a.year||'').replace(/\b(?:my|favou?rite|is|no|yes|but|instead|really|love|good|great|nice|one|maybe|kind|sort|of|oh|um|uh|how|about|think|hmm|thinking|feel|feeling|let|lets|us|i|ill|have|do|got|just)\b/g,' ').replace(/\s+/g,' ').trim()},{song:a.song||a.topic});
  if(tool==='play_show') return a.query?place(a.query,t):find('random_show',{});
  if(['find_show','match_show','on_this_day','random_show'].includes(tool)) return tool==='find_show'?place(a.query,t):find(tool,a);
  if(tool==='guess'&&a.query) return place(a.query,t);
  return {do:'chat'};
}
function place(q,t){
  if(ABOUT.test(t)) return {do:'chat'};
  // Before looking for a place by this name, see whether it is a song the recognizer misspelled.
  const s=closeTo(q)||closeTo(t,TITLES,.82), p=closeTo(q,PLACES); if(s&&!(p&&p.s>=s.s)) return find('song',{song:s.name,where:words(q).replace(s.said,'').replace(/\b(?:from|in|at|the|a)\b/g,'').trim()},{song:s.name});
  return find('find_show',{query:q,limit:25},p&&p.s<1&&p.said?{maybe:words(q).replace(p.said,words(p.name))}:{});
}

// ── Shows that fit, best first. Each: {date, song?, note?} ──
const shuffle=a=>{for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]];} return a;};
const good=k=>Object.hasOwn(d.shows,k)&&!d.shows[k].other, whole=k=>!d.shows[k].partial;
const order=ds=>{const o=shuffle(ds.filter(good)), w=k=>(whole(k)?0:2)+(d.shows[k].type==='aud'?1:0); return o.sort((a,b)=>w(a)-w(b));};
export async function search(w){
  const {tool,args:a}=w;
  if(tool==='date'){
    if(good(a.date)||Object.hasOwn(d.shows,a.date)) return {list:[{date:a.date,song:w.song}]};
    const t=Date.parse(a.date); if(Number.isNaN(t)) return {list:[]}; if(a.date<'1965-01-01'||a.date>'1995-12-31') return {list:[],years:true};
    return {list:[...d.dates].filter(good).sort((x,y)=>Math.abs(Date.parse(x)-t)-Math.abs(Date.parse(y)-t)).slice(0,5).map(date=>({date})),near:true};
  }
  if(tool==='song'){
    const all=(d.songs.get(a.song)||[]).filter(good); let some=all;
    if(a.where){const r=await mcp('find_show',{query:a.where,limit:50}), keys=new Set(yearOnly(a.where)?all.filter(x=>x.startsWith(yearIn(a.where))):(r.shows||[]).map(s=>s.date)); some=all.filter(x=>keys.has(x));}
    const loose=!some.length&&!!a.where; if(loose) some=all;
    // Start from the longer versions: that is usually what someone asking for a song hopes for.
    const top=(await mcp('longest_versions',{song:a.song,limit:10}).catch(()=>({}))).versions||[], first=shuffle(top.map(v=>v.date).filter(x=>some.includes(x)));
    return {list:[...new Set([...first,...order(some)])].slice(0,40).map(date=>({date,song:a.song})),loose};
  }
  if(tool==='longest_versions'){const r=await mcp(tool,a); return {list:(r.versions||[]).map((v,i)=>({date:v.date,song:v.song,note:`${i?'One of the longest':'The longest'} ${v.song} on tape, ${v.length}`}))};}
  if(tool==='random_show'){const r=await mcp(tool,a); const more=order(d.dates.filter(k=>!a.year||k.startsWith(a.year))).slice(0,8); return {list:[...new Set([...(r.date&&whole(r.date)?[r.date]:[]),...more])].map(date=>({date})),surprise:true};}
  let r=await mcp(tool,a), loose=false;
  if(!r.shows?.length&&tool==='match_show'){const {flow,...b}=a; if(flow) r=await mcp(tool,b); if(!r.shows?.length){const {query,...c}=b; if(query&&Object.keys(c).length){loose=true;r=await mcp(tool,c);}}}
  if(!r.shows?.length&&w.maybe){loose=true;r=await mcp(tool,{...a,query:w.maybe});}
  const l=(r.shows||[]).filter(s=>good(s.date)).map(s=>({date:s.date,note:s.feel}));
  if(tool!=='match_show'){const by=new Map(l.map(x=>[x.date,x])); return {list:order([...by.keys()]).map(k=>by.get(k)),loose};}
  return {list:l,loose};
}
const yearOnly=s=>/^\s*19\d\d\s*$/.test(s);

// ── Talk ──
const SYSTEM=`You are Bertha, an old Deadhead answering the Dial-A-Dead phone line. You are a fictional character and an AI. If asked, say so. Never claim to be Jerry Garcia or any real person.
Speak in one or two short, warm, unhurried sentences, a little amused. Plain words only: no lists, links, symbols or emoji.
Use ONLY the facts given below. If they do not answer the question, say you are not sure and offer to find a tape instead. Never guess a date, place, name or song.`;
const spoken=s=>s.replace(/https?:\/\/\S+/g,'').replace(/\[[^\]]*\]|[*_#`"“”]/g,' ').replace(/[\u{1F000}-\u{1FFFF}\u2600-\u27BF]/gu,'').replace(/\(([^)]*)\)/g,(m,x)=>/\d{4}|born|;/.test(x)?'':`, ${x},`).replace(/[–—]/g,', ').replace(/\s+([,.?!])/g,'$1').replace(/,\s*,/g,',').replace(/\s+/g,' ').trim();
const sentences=s=>s.match(/(?:\b(?:Mr|Mrs|Dr|St|Jr|vs|No|[A-Z])\.|[^.!?])+[.!?]+(?=\s|$)|[^.!?]+$/g)?.map(x=>x.trim()).filter(x=>x.length>1)||[];
// "13:04" and "3 hr 34 min" the way a person says them.
const aloud=s=>String(s||'').replace(/\b(\d+):(\d\d)\b/g,(m,a,b)=>`${+b>=30?+a+1:a} minutes`).replace(/(\d+) hr\b/g,(m,h)=>h+(h==='1'?' hour':' hours')).replace(/hours? (\d+) min\b/g,m=>m.replace(' ',' and ').replace(/min$/,'minutes')).replace(/(\d+) min\b/g,'$1 minutes');
// The sentence in the band history that answers the question, if one plainly does.
const STEM={wrote:'writ',written:'writ',writing:'writ',writes:'writ',writer:'writ',died:'die',dead:'dead',death:'die',dying:'die',born:'born',birth:'born',joined:'join',left:'leav',leave:'leav',played:'play',began:'start',formed:'start',founded:'start',started:'start',sang:'sing',sung:'sing',singer:'sing'};
const stem=w=>STEM[w]||(w.length>5?w.slice(0,5):w);
const DULL=new Set('the a an and or of in on at to is was were are be been did do does who what when where why how year time many much that this it its they them their he she his her him with for from by you me i know think tell about there any ever band grateful dead kind get got have has had real really some old'.split(' '));
function bestLine(t,lines){
  const q=[...new Set(words(t).split(' ').filter(w=>w.length>1&&!DULL.has(w)).map(stem))]; if(q.length<2) return '';
  const when=/\b(?:when|what year|how old)\b/.test(t); let best='',top=0;
  for(const l of lines){if(l.length>260) continue; const k=new Set(words(l).split(' ').map(stem)), n=q.filter(w=>k.has(w)).length/q.length+(when&&/\d{4}/.test(l)?.1:0)-l.length/5000; if(n>top){top=n;best=l;}}
  return top>=.74?best:'';
}
// Is this article about what was asked? All of its name for a plain reading, any of it for a single line.
const onTopic=(title,t,whole)=>{const k=words(t).split(' ').map(stem), w=words(title.replace(/"[^"]*"/g,'').replace(/\(.*?\)/g,'')).split(' ').filter(x=>x.length>2&&!DULL.has(x)), nick=(title.match(/"([^"]+)"/)||[])[1];
  return nick&&k.includes(stem(words(nick)))||w.length>0&&(whole?w.every(x=>k.includes(stem(x))||k.includes(stem(x+'s'))||k.includes(stem(x.replace(/s$/,'')))):w.some(x=>k.includes(stem(x))));};
const WROTE=JSON.parse(readFileSync(new URL('writers.json',import.meta.url),'utf8'));
function writers(t){
  if(!/\b(?:who (?:wrote|composed|penned)|whose song|written by|who did .* write)\b/.test(t)) return null;
  const k=' '+words(t)+' ', hit=TITLES.filter(([w])=>k.includes(' '+w+' ')).sort((a,b)=>b[0].length-a[0].length)[0]?.[1]||closeTo(t.replace(/.*\bwrote\b/,''))?.name, w=hit&&WROTE[hit];
  if(!w) return ''; if(w[0]==='traditional') return `${hit} is an old traditional tune. Nobody knows who wrote it first.`; if(w[0]==='the whole band') return `The whole band gets the credit for ${hit}.`;
  return `${hit} is credited to ${w.length>1?w.slice(0,-1).join(', ')+' and '+w.at(-1):w[0]}.`;
}
let busy=0; export const modelOn=()=>!!LLM;
// Facts for a question: the show on the table, or the site's band history.
export async function factsFor(q,about){
  const t=tidyWords(q), y=yearIn(t), bits=[]; let first='', plain=false;
  if(about){const r=await mcp('feel_show',{date:about.date}).catch(()=>({})); const n=(r.numbers||[]).map(x=>x.value).filter(Boolean); const long=(n[1]||'').match(/longest song ([^,]+), ([\d:]+)/); first=aloud([about.note||r.feel,long?`${long[1]} goes ${long[2]}`:'',n[0]&&`${n[0]} in all`].filter(Boolean).join('. ')+'.'); plain=!!(about.note||r.feel||n.length);
    const s=d.shows[about.date]; bits.push(`The show: ${about.date}, ${s.venue}, ${s.city}. ${s.type==='aud'?'An audience tape.':'A soundboard tape.'} ${about.note||r.feel||''}. ${n.join('. ')}.`);}
  else if((first=writers(t))!==null){bits.push(first);plain=true;}
  else if((first=y&&/\bkeyboard|piano/.test(t)?'':KNOWN.find(([re])=>re.test(t))?.[1]||'')){bits.push(first);plain=true;}
  else{
    if(y&&/\b(?:keyboard\w*|piano|organ|keys)\b/.test(t)){const r=await mcp('find_show',{query:y,limit:1}).catch(()=>({})), k=r.shows?.[0]?.keyboard_era; if(k){first=`In ${y} that was ${k}.`;bits.push(`In ${y} the keyboard player was ${k}.`);plain=true;}}
    const r=await mcp('dead_history',{query:t.replace(/^(?:tell me (?:a story |something )?about|do you know(?: about)?|what do you know about) /,'').slice(0,200)}).catch(()=>({}));
    const all=[]; for(const x of (r.articles||[]).slice(0,3)){const s=sentences(spoken(x.text||'')); if(onTopic(x.title,t)) all.push(...s); bits.push(`${x.title}: ${s.join(' ').slice(0,900)}`); if(!first&&/^(?:tell me|what(?:'s| is| was| were| are) |who(?:'s| is| was) |explain|do you know)/.test(t)&&onTopic(x.title,t,true)) plain=true;      // "tell me about Pigpen", and the article is Pigpen's: read it, no thinking needed
      if(plain&&!first) first=s.slice(0,s[0]?.length+(s[1]?.length||0)<240?2:1).join(' ');}
    if(!plain){const l=bestLine(t,all); if(l){first=l;plain=true;}}
  }
  return {facts:bits.join('\n'),first,plain};
}
// Real facts first, in the words of the site's own data. The model is for what those can't cover: a small one guesses.
// Gives sentences one at a time, as soon as each is finished. Falls back to the plain facts when there is no model, or it is slow or busy.
export async function *answer(q,{about,talk=[]}={}){
  const f=await factsFor(q,about); let sent=0;
  if(LLM&&!f.plain&&busy<(+process.env.DAD_LLM_CALLS||2)) try{
    busy++; const stop=new AbortController(), t=setTimeout(()=>stop.abort(),14000);
    try{
      const r=await fetch(LLM+'/v1/chat/completions',{method:'POST',headers:{'Content-Type':'application/json'},signal:stop.signal,body:JSON.stringify({model:MODEL,stream:true,temperature:.4,max_tokens:80,
        messages:[{role:'system',content:`${SYSTEM}\n\nFACTS\n${f.facts||'None.'}`},...talk.slice(-4),{role:'user',content:q.slice(0,400)}]})});
      if(!r.ok) throw new Error('model '+r.status);
      // A number the facts don't hold is a guess, and a sentence with a guess in it is not said.
      const known=new Set((f.facts+' '+q+' '+tidyWords(q)).match(/\d+/g)||[]), safe=s=>(s.match(/\d+/g)||[]).every(n=>known.has(n)||known.has('19'+n))&&!/\bas an ai language|i(?:'m| am) jerry|real jerry/i.test(s);
      let buf='',text='';const dec=new TextDecoder();
      out:for await(const b of r.body){buf+=dec.decode(b,{stream:true});let i;while((i=buf.indexOf('\n'))>=0){const l=buf.slice(0,i).trim();buf=buf.slice(i+1);if(!l.startsWith('data:')||l.includes('[DONE]')) continue;
        text+=JSON.parse(l.slice(5)).choices?.[0]?.delta?.content||''; const m=text.match(/^\s*(.{12,}?[.!?])\s/s); if(m){text=text.slice(m[0].length);const s=spoken(m[1]);if(s&&safe(s)){yield s;if(++sent===2) break out;}}}}
      const s=spoken(text); if(sent<2&&/[.!?]$/.test(s)&&safe(s)){sent++;yield s;}
    }finally{clearTimeout(t);stop.abort();}
  }catch(e){if(e.name!=='AbortError') console.error('model',e.message);}finally{busy--;}
  if(!sent&&f.first) for(const s of sentences(f.first).slice(0,3)) yield s;
}
