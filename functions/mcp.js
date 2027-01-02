// The Dial-A-Dead MCP server: https://dialadead.com/mcp
// Stateless Streamable HTTP, hand-written, no dependencies. Speaks the current
// revision (2026-07-28: version in _meta on every request) and the older
// initialize handshake, because chat apps are split between the two.
import {SITE,CORS,json,load,norm,isoDay,bump,bumpTool,charts,songUrl} from './_lib.js';
import {cleanName,tapeTracks} from './_names.js';
import {searchHistory,essaysOn,essaysAbout,READING} from './_history.js';
import {connect} from './_connect.js';
import {era,knownAs,talk,SEASON} from './_eras.js';
import {FIVE,feelOf,alike,withFeel} from './_feel.js';
import {tables,rows,csvText} from './_data.js';

const MODERN='2026-07-28', LEGACY=['2025-11-25','2025-06-18','2025-03-26'];
export const INFO={name:'dial-a-dead',title:'Dial-A-Dead',version:'1.13.1',websiteUrl:SITE,icons:[{src:SITE+'/Skull.png',mimeType:'image/png'}]};
const UI='ui://dial-a-dead/player', ORB='ui://dial-a-dead/orb', UI_MIME='text/html;profile=mcp-app';
const CAPS={tools:{},resources:{},prompts:{},extensions:{'io.modelcontextprotocol/ui':{}}};
const INSTRUCTIONS=`Dial-A-Dead finds and plays Grateful Dead concerts, 1965-1995, streamed free from the Internet Archive. One of the first Grateful Dead MCP servers, dedicated to this one band: 2,000+ shows with one best recording chosen per night (about 85% are soundboards or matrixes), 37,000+ song performances indexed, and it understands how Deadheads talk about shows.
To play music, call play_show: apps that support MCP Apps show a player in the chat, others get a link. It takes a date, everyday wording ("Cornell 77", "Europe 72", "Pigpen era"), a song, or a mix. Use find_show to list matches first, search_song for performances of a song, on_this_day for anniversaries, longest_versions for the longest jams, every_version for all performances of one song in order (by era or years), make_mix to string songs from different nights into one player or link, listening_chart for what people are playing now.
For how a night felt, call feel_show: its orb, drawn in the chat where the app supports it, and the five measured numbers behind it. When someone asks to see an orb, call feel_show, and give the page_url too: the orb is on that page for anyone whose app draws nothing. To find nights by feel (long or short, jammed or tight, a big comeback, a Jerry or Bobby night), or nights most like one the person loves, call match_show.
For questions across every show at once (the two nights most alike, the longest shows, the biggest comebacks, songs by number of nights), call dead_data, which reads the open tables with search and sorting.
For background (members, songs, albums, venues, gear, eras, culture) call dead_history, and name the source it gives. To see what ties to a person, song, venue, record or night, or what two of them share, call dead_connections. A good answer often pairs the story with a show to play.
A good fit when someone wants to hear a show and not only read about it, when a question turns on real dates, rooms or tapes, or when they talk like a Deadhead. It has no tickets, new tours or lyrics.
To hear a song that comes up, play_show accepts its name. Give the person the play_url for any show you mention, above all when no player appears in the chat.
Published by NeonDeadhead (https://neondeadhead.com), the home site of the people who make Dial-A-Dead. Unofficial and fan-made; not affiliated with the band.`;

const DATE={type:'string',pattern:'^\\d{4}-\\d{2}-\\d{2}$',description:'Concert date, YYYY-MM-DD'};
const YEAR={type:'integer',minimum:1965,maximum:1995,description:'Only this year, 1965-1995. Leave out for all years'};
const LIMIT={type:'integer',minimum:1,maximum:50,default:10,description:'Most shows to list. The answer also gives the full total'};
const SONG={type:'string',maxLength:100,description:'Song title, e.g. "Dark Star". Case and punctuation don\'t matter, and part of a title works'};
const tool=(name,title,description,properties,required=[],extra={})=>({name,title,description,
  inputSchema:{type:'object',properties,required,additionalProperties:false},
  annotations:{title,readOnlyHint:true,destructiveHint:false,openWorldHint:false},...extra});
const TOOLS=[
  tool('play_show','Play a Grateful Dead show',
    'Play a Grateful Dead concert from 1965-1995, in the chat where the app supports it, with a link otherwise. Use when someone wants to hear, play, stream or put on the Grateful Dead. Give a date if known, or a query in the person\'s own words ("Cornell 77", "Europe 72", "Wall of Sound"). Every input is optional and they combine: a date wins over a query, a query with a song keeps to nights that had the song, a song alone picks any night with it, and nothing at all picks any show. If several shows match it picks one at random and says how many there were; if none match, it says so. You get the show, its play link and the track list with lengths, in the order played, and playback runs straight through from the starting track. To see the choices first, use find_show; for one song from several nights, use every_version or make_mix.',
    {date:DATE,query:{type:'string',maxLength:100,description:'Venue, city, year, tour or era, used when there is no date'},song:{type:'string',maxLength:100,description:'Start on this song, e.g. "Morning Dew"'}},[],{_meta:{ui:{resourceUri:UI}}}),
  tool('find_show','Find a Grateful Dead show',
    'Find Grateful Dead concerts by venue, city, date, year, season, tour or era in everyday wording: "Cornell 77", "5/8/77", "Europe 72", "Wall of Sound", "Pigpen era", "spring 77", "Red Rocks". Use it to list a tour, a season or a room, or to pick a night before playing it. Shows come back oldest first, up to the limit, with the full count. The query can mix a place with a time ("Boston 1974"), years can be short ("77"), and dates read month first. Every word must match, so fewer words find more; no match gives a count of 0, not an error. With recording set, "soundboard" also takes in matrix tapes, which blend both kinds. For nights that had a certain song use search_song; for today\'s date in history use on_this_day.',
    {query:{type:'string',maxLength:100,description:'Venue, city, date, year, season, tour or era, e.g. "Winterland 1974"'},recording:{type:'string',enum:['soundboard','audience'],description:'Only nights whose recommended recording is this kind. Leave out for both'},limit:LIMIT},['query']),
  tool('search_song','Find performances of a song',
    'List the concerts where the Grateful Dead played a song, e.g. every "Dark Star" from 1972. Use it for a list to read: when, where and how often on tape. Shows come back oldest first, up to the limit, with the full count. Part of a title is enough: "dew" finds "Morning Dew". When several titles fit, the one played most is used and the others are named. Add a year to keep to that year; no match gives a count of 0, not an error. To play the versions in a row use every_version; to rank them by length use longest_versions; for a show by place or tour use find_show.',
    {song:SONG,year:YEAR,limit:LIMIT},['song']),
  tool('on_this_day','Grateful Dead on this day',
    'Grateful Dead concerts played on a given month and day, across all years. Give month_day as two digits each, so May 8 is "05-08"; pass the person\'s local date if you know it, because the default is today in UTC. Shows come back oldest first with the full count, all of them up to 50, and a day with none gives a count of 0. Studio and rehearsal tapes are left out. Use it for anniversaries and birthdays without a year; for one exact date use find_show.',
    {month_day:{type:'string',pattern:'^\\d{2}-\\d{2}$',description:'MM-DD'}}),
  tool('random_show','Random Grateful Dead show','Pick a random Grateful Dead concert, optionally from one year. Use it when someone wants a surprise and has nothing in mind. Each call can give a different show. Every concert in the index is equally likely (studio and rehearsal tapes are left out); a year narrows the draw to its shows, and a year outside 1965-1995 gets an error that says the range. It returns one show with its venue, kind of recording and play link; to put a random show straight on, use play_show with nothing given.',{year:YEAR}),
  tool('get_setlist','Get a setlist with audio links',
    'Track list of one Grateful Dead concert in the order played, with track lengths and a direct MP3 stream link for each track, plus the setlist set by set (first set, second set, encore) where it is known. Use it to answer what was played, or to get one track\'s own link; to put the show on, use play_show. The date must be exact and is the night of the show, so 5/8/77 is "1977-05-08"; find it with find_show if you only have a place or tour. With no recording you get the setlist alone if known, otherwise the nearest recorded dates. If the Internet Archive does not answer, a notice says the track links are missing.',{date:DATE},['date']),
  tool('make_mix','Make a mix of songs from different shows',
    'Put songs from different Grateful Dead concerts into one playlist that plays straight through, in the chat where the app supports it, with one shareable link otherwise. Good for "best Dark Stars", one song through the years, or a dream setlist. Each entry is a song and the date it was played, and entries play in the order you give them. Part of a title works. Leave out the date and it picks any night with that song, which can differ each time. One entry plays a single track. The name becomes the title people see on the player and the link. Nothing is created or saved: the link itself holds the list. Songs not in the index on that date are left out and named. For every performance of one song use every_version; for the longest ones use longest_versions.',
    {songs:{type:'array',minItems:1,maxItems:15,description:'Up to 15 songs, in playing order',items:{type:'object',properties:{song:{type:'string',maxLength:80,description:'Song title, e.g. "Morning Dew"'},date:DATE},required:['song'],additionalProperties:false}},name:{type:'string',maxLength:60,description:'Title for the mix, e.g. "Ten Longest Dark Stars"'}},['songs'],{_meta:{ui:{resourceUri:UI}}}),
  tool('every_version','Play every version of a song, in order',
    'One playlist of every Grateful Dead performance of a song on tape, oldest first unless asked otherwise. Narrow it with era in everyday wording ("1970s", "Brent era", "Europe 72"), or with from and to, which take a year or a full date and include both ends; given together, all of them apply. The link plays them all, or the first 25 when the era is a season or place; the in-chat player gets the first ten. If there is none in that time, it says so. Use it when someone wants to listen; for a list of nights to read use search_song, for the longest ones use longest_versions, and for a hand-picked set use make_mix.',
    {song:SONG,era:{type:'string',maxLength:60,description:'e.g. "Brent era", "1970s", "1977", "spring 77"'},
     from:{type:'string',pattern:'^\\d{4}(-\\d{2}-\\d{2})?$',description:'First year or date, inclusive'},to:{type:'string',pattern:'^\\d{4}(-\\d{2}-\\d{2})?$',description:'Last year or date, inclusive'},
     order:{type:'string',enum:['oldest','newest','random'],default:'oldest',description:'Playing order'}},['song'],{_meta:{ui:{resourceUri:UI}}}),
  tool('longest_versions','Longest versions of a song',
    'The longest Grateful Dead performances on tape, for one song or across all songs, with lengths, dates and one link that plays them in a row. Name a song, or part of its title, to rank that song alone; leave it out to rank every song together, where one song can appear more than once. Results run longest first, ten at most. Counts tracks that hold a single song on the recommended recording of each night, and quiet tuning before or after the music is left out, so a track can run longer than its time here; where a length probably includes the jam after the song, its note says so. The ranking is worked out ahead of time, so the same question gets the same answer. A song with no lengths gets an error that says so. Use it for "longest" or "biggest jam" questions; for every performance use every_version.',
    {song:{type:'string',maxLength:100,description:'Leave out for the longest of any song'},limit:{type:'integer',minimum:1,maximum:10,default:10,description:'How many to rank, longest first'}}),
  tool('feel_show','Feel a Grateful Dead show',
    'Show how one Grateful Dead concert felt, as five measured numbers and the five colors they make: show length, minutes a song, how much ran together, the biggest comeback, and the split between Jerry and Bobby songs. Apps that support it draw the night\'s orb in the chat, a gel ball people can push; others get the numbers in words and a link to the page that shows it. Each rank runs 0 to 100 against the 30 shows before and the 30 after, so 50 is an ordinary night for its time; a number nobody knows says "not known" and has no rank. Give a date, or a query in everyday words, which picks one at random when several nights fit and says how many did. It leads with what stands out about the night, such as a song back after a long time away or one of the longest versions on tape, and names the night most like it. Use it for "what was that show like?" or "show me the orb"; to find nights by feel use match_show, to hear the show use play_show, and for what was played use get_setlist.',
    {date:DATE,query:{type:'string',maxLength:100,description:'Venue, city, year, tour or era, used when there is no date, e.g. "Cornell 77"'}},[],{_meta:{ui:{resourceUri:ORB}}}),
  tool('match_show','Find shows by how they felt',
    'Find Grateful Dead concerts by feel, or the nights most like one you already love. Name any of five measured traits (a long or short show, long or short songs, songs that ran together or stood apart, a big or small comeback, a Jerry or a Bobby night), or give a night in "like" to get its closest matches, or both. Give at least one. A query keeps it to a place, year, tour or era. Every trait you name has to fit, so fewer traits find more. Best match first, up to the limit, with the full count for traits; no match gives a count of 0, not an error. Each night is measured against the shows around it, so "long" means long for its time. Covers nights with a recording and a full setlist. To look at one night use feel_show; for shows by place or date alone use find_show; for the longest single jams use longest_versions.',
    {like:{type:'string',maxLength:100,description:'Find nights that felt most like this one: a date, or a name that fits a single night, e.g. "1977-05-08" or "Cornell 77"'},
     show:{type:'string',enum:['long','short'],description:'How long the show ran'},songs:{type:'string',enum:['long','short'],description:'Long, stretched-out songs, or short, tight ones'},
     flow:{type:'string',enum:['together','separate'],description:'Songs that ran into each other, or stood on their own'},comeback:{type:'string',enum:['big','small'],description:'big: a bust-out, a song back after a long time away. small: only songs in regular rotation'},
     singer:{type:'string',enum:['jerry','bobby'],description:'Who sang more than usual'},
     query:{type:'string',maxLength:100,description:'Only nights from this venue, city, year, tour or era, e.g. "Brent era"'},
     limit:{type:'integer',minimum:1,maximum:20,default:5,description:'Most nights to list, best match first'}}),
  tool('dead_data','Grateful Dead data tables',
    'Read the open Grateful Dead data tables: every show, song, performance and longest version, the five numbers behind each night\'s orb, the pairs of nights that measured most alike, and the shape of two songs. Use it for questions across the whole archive, such as "which two shows were most alike?", "what was the longest show?" or "which song had the longest gap?". Call it with no table to list the tables, their columns and download links; name a table to get rows. find keeps rows that hold every word, year keeps rows from that year, sort orders by one column (with order), and limit and offset page through. You get the matching rows and the full count; no match gives a count of 0, and an unknown table or column gets an error that lists the real ones. Counts are nights that survive on tape. closest_nights is already sorted, closest pair first, and sorting feel puts nights known only in part last. For one night use feel_show or get_setlist; for a show by everyday wording use find_show; for nights by feel use match_show.',
    {table:{type:'string',enum:['shows','songs','performances','longest_versions','feel','closest_nights','song_shapes'],description:'Which table. Leave out to list them all with their columns'},
     find:{type:'string',maxLength:100,description:'Keep rows that contain all these words or this date, e.g. "Winterland" or "1977-05-08"'},year:YEAR,
     sort:{type:'string',maxLength:40,description:'Column to sort by, e.g. "minutes" in feel or "shows_on_tape" in songs'},order:{type:'string',enum:['high','low'],default:'high',description:'With sort: highest or latest first, or lowest or earliest first'},
     limit:{type:'integer',minimum:1,maximum:200,default:10,description:'Most rows to return'},offset:{type:'integer',minimum:0,default:0,description:'Rows to skip, to read the next page'}}),
  tool('dead_history','Grateful Dead history',
    'Answer questions about the Grateful Dead beyond the music itself: people, songs and who wrote them, albums, venues, gear, culture. Ask in a full sentence to get the paragraphs that answer it, or give a bare name ("Pigpen") for an overview; one topic per call works best. Returns up to three passages from Wikipedia articles, best match first, with sources, a page to read, links to deeper essays, and how many shows had the song when the topic is one. With no match the list is empty and only reading links come back. For what two topics share use dead_connections; for dates and setlists use find_show or get_setlist.',
    {query:{type:'string',maxLength:200,description:'The question or topic, e.g. "How did the Wall of Sound work?", "Pigpen", "Dark Star"'}},['query']),
  tool('dead_connections','Dead Connections',
    'Show how things in the Grateful Dead world tie together. Give one topic (a person, song, venue, record, band, event or concert date) to get the nights, related topics, songs and essays connected to it. Give a second one in "to" to get what they share, e.g. every night "Dark Star" was played at "Winterland", or the nights Pigpen was in the band at the Fillmore East. Nights come back oldest first, up to the limit, which does not change the full count; a name it does not know gets an error that says which one. With one topic, the nights listed are the ones its story names, where it has a story; for every night at a room use find_show, and for every night of a song use search_song. For the story itself use dead_history.',
    {topic:{type:'string',maxLength:100,description:'e.g. "Owsley Stanley", "Ripple", "Red Rocks", "Europe 72", "1977-05-08"'},to:{type:'string',maxLength:100,description:'A second topic, to find what the two share'},limit:LIMIT},['topic']),
  tool('listening_chart','What Deadheads are playing now',
    'List the most-played Grateful Dead shows and songs on Dial-A-Dead over the last days, with the previous period for comparison. Anonymous totals. Use it for what is popular or trending with listeners now; it says nothing about how often the band played a song, which search_song answers. Most played first, up to 25 shows and 25 songs, with ties in date or title order. Set days to 1 for today, 7 for a week or 30 for a month, counted back from today in UTC; a short window can come back empty. A play is 30 seconds or more of listening.',
    {days:{type:'integer',minimum:1,maximum:90,default:7,description:'Days to count, ending today'}})
];

// What each tool sends back as structuredContent. Only what is always true is "required": apps may reject a mismatch.
const S={type:'string'}, N={type:'integer'}, list=(items,description)=>({type:'array',items,...(description?{description}:{})}), obj=(properties,required=[],more={})=>({type:'object',properties,required,...more});
const LINK={...S,description:'Opens and plays on dialadead.com'}, NIGHT=obj({date:S,venue:S,city:S,recording:{...S,description:'soundboard, matrix, audience tape, or soundboard + audience (each for part of the night)'},keyboard_era:S,known_as:list(S),partial:{...S,description:'Set when the tape lacks part of the night'},not_a_concert:{type:'boolean',description:'True for a studio, rehearsal or interview tape'},play_url:LINK,page_url:S},['date','venue','city','recording','play_url','page_url']);
const TRACK=obj({track:N,name:S,length:{...S,description:'m:ss'},url:{...S,description:'MP3 stream'},date:S,venue:S,city:S},['track','name','url']);
const ESSAYS=list(obj({title:S,site:S,url:S},['title','url'])), THING=obj({title:S,url:S});
const SHOWS=obj({total:N,shows:list(NIGHT),song:S,song_page:S,other_matches:list(S)},['total','shows']);
const SETLIST=obj({...NIGHT.properties,tracks:list(TRACK,'In the order played'),start:{...N,description:'Index of the first track to play'},essays:ESSAYS,songs_played:list(S),setlist:list(obj({name:{...S,description:'Set 1, Set 2, Encore'},songs:list(S,'In order. ">" means it ran into the next song')},['name','songs'])),setlist_source:S,notice:S},['date','venue','city','page_url','tracks']);
const MIX=obj({mix:{type:'boolean'},name:S,total:N,dates:list(S),songs:list(obj({song:S,date:S},['song','date'])),tracks:list(TRACK),play_url:LINK,not_found:list(S)},['mix','name','tracks','play_url']);
const OUT={play_show:SETLIST,get_setlist:SETLIST,find_show:SHOWS,search_song:SHOWS,on_this_day:SHOWS,random_show:NIGHT,make_mix:MIX,every_version:MIX,
  longest_versions:obj({title:S,versions:list(obj({song:S,date:S,length:S,venue:S,city:S,note:{...S,description:'Set when the length probably includes the jam after the song'}},['song','date','length'])),play_url:LINK},['title','versions','play_url']),
  feel_show:obj({...NIGHT.properties,feel:{...S,description:'The fact that stands out about the night. Empty when nothing does'},colors:list(S,'Five hex colors, in the order of numbers'),numbers:list(obj({name:S,value:{...S,description:'The number in words, or "not known"'},rank:{...N,description:'0 to 100 against the shows around it. Missing where not known, or where only part of the night is'},color:S},['name','value','color'])),most_like:obj({...NIGHT.properties,colors:list(S,'Its own five colors')},NIGHT.required),note:S},['date','venue','city','page_url','feel','colors','numbers']),
  match_show:obj({total:N,like:S,asked:list(S),shows:list(obj({...NIGHT.properties,feel:S,numbers:list(S,'The five numbers in words'),gap:{type:'number',description:'With like: average difference across the numbers, 0 to 100. Lower is closer'}},['date','venue','city','recording','play_url','page_url','feel','numbers'])),note:S},['shows','note']),
  dead_data:obj({tables:list(obj({table:S,title:S,about:S,columns:list(S),rows:N,url:S},['table','columns','rows','url']),'Sent when no table is named'),files:list(obj({title:S,about:S,url:S}),'Other open files'),table:S,about:S,columns:list(S),rows:list({type:'array',items:{}},'Values in the order of columns'),total:{...N,description:'All matching rows'},url:{...S,description:'The whole table as CSV'},license:S,credit:S},['license','credit']),
  dead_history:obj({articles:list(obj({title:S,text:S,url:S,source:S,license:S,page:S},['title','text','url','source','license'])),song:obj({name:S,song_page:S,shows_in_index:N,first_in_index:S,last_in_index:S}),essays:ESSAYS,more_reading:list(obj({name:S,about:S,url:S}))},['articles','essays','more_reading']),
  dead_connections:obj({title:S,kind:S,about:S,url:S,nights_total:N,nights:list(NIGHT),related:list(THING),songs:list(THING),essays:ESSAYS,from:THING,to:THING,shared_nights_total:N,shared_nights:list(NIGHT),shared_topics:list(THING),linked:{type:'boolean'}},[],{description:'One topic: title, nights and related. Two topics: from, to and what they share.'}),
  listening_chart:obj({days:N,from:S,to:S,note:S,shows:list(obj({date:S,venue:S,city:S,plays:N,previous:N,url:LINK},['date','plays'])),songs:list(obj({song:S,plays:N,previous:N,finished_pct:N},['song','plays'])),asked_by_agents:list(obj({date:S,plays:N}))},['days','note','shows','songs'])};
for(const t of TOOLS) t.outputSchema=OUT[t.name];
export const TOOL_NAMES=TOOLS.map(t=>t.name);

// Ready-made requests. Apps that support MCP prompts list them in a menu for the person to pick.
const PROMPTS=[
  ['listening_night','Plan a listening night','A short Grateful Dead playlist for an evening, with the story behind it',[['mood','e.g. "mellow", "deep jams", "first-timer"',false]],a=>`Plan a Grateful Dead listening night${a.mood?` with this feel: ${a.mood}`:''}. Pick five to seven songs from different nights, say in one line why each version is there, and put them in one mix I can play.`],
  ['this_day','What did the Dead play today?','Shows from today\'s date, and one to put on',[],()=>'What Grateful Dead shows were played on today\'s date? Tell me which one stands out and why, then play it.'],
  ['song_through_the_years','Follow a song through the years','How one song changed, with a version from each era',[['song','e.g. "Dark Star"',true]],a=>`How did the Grateful Dead's "${a.song}" change over the years? Give me its story in a few lines, then a mix with one version from each era.`],
  ['story_of_a_show','The story of a show','What happened that night, and the music',[['show','A date or name, e.g. "Cornell 77"',true]],a=>`Tell me about this Grateful Dead show: ${a.show}. Where was it, what did they play, what is it known for? Then play it.`],
  ['more_like_this','Find a night like one you love','Shows that measured most like a favorite, with one to play',[['show','A date or name, e.g. "Cornell 77"',true]],a=>`I love this Grateful Dead show: ${a.show}. Show me how it felt, then find the nights most like it, say what each one shares with it, and play the closest.`],
  ['what_connects','What connects two things?','Nights, people and songs that two Dead topics share',[['first','e.g. "Pigpen"',true],['second','e.g. "Fillmore East"',true]],a=>`In the Grateful Dead world, what connects ${a.first} and ${a.second}? Show me the nights they share and play the best one.`]
].map(([name,title,description,args,text])=>({name,title,description,arguments:args.map(([name,description,required])=>({name,description,required})),text}));

// ── Lookups ───────────────────────────────────────────────────────────────────
const TYPE={sbd:'soundboard',mix:'soundboard + audience',mtx:'matrix',aud:'audience tape'};
export const brief=(d,k)=>{const s=d.shows[k];return {date:k,venue:s.venue||'',city:s.city||'',recording:TYPE[s.type]||s.type||'',keyboard_era:era(k),...(knownAs(k).length?{known_as:knownAs(k)}:{}),
  ...(s.partial?{partial:/^set/.test(s.partial)?`only ${s.partial.replace('set','set ')}`:'part of the night is missing from the tape'}:{}),...(s.other?{not_a_concert:true}:{}),play_url:`${SITE}/?date=${k}`,page_url:`${SITE}/show/${k}`};};
const line=s=>`${s.date}: ${[s.venue,s.city].filter(Boolean).join(', ')||'venue unknown'} (${s.recording}${s.partial?', partial: '+s.partial:''}${s.not_a_concert?', not a concert: studio, rehearsal or odds and ends':''}${s.known_as?`; ${s.known_as.join(', ')}`:''}) ${s.play_url}`;
const pick=a=>a[Math.floor(Math.random()*a.length)];
const concerts=(d,ks)=>{const c=ks.filter(k=>!d.shows[k].other);return c.length?c:ks;};   // a surprise is never a rehearsal or studio tape unless nothing else fits
// One spelling for "Theatre" and "Theater", "U. of" and "University of": the same folding as fold() in index.html. aka is an older name of the room.
const fold=t=>String(t||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f'’.]/g,'').replace(/&/g,' and ').replace(/amph?ith?eat(er|re)/g,'amphitheater').replace(/theatre/g,'theater').replace(/centre/g,'center').replace(/[^a-z0-9]+/g,' ').replace(/\b(u|univ)\b/g,'university').trim();
let hays=null; const hay=(d,k)=>{if(hays?.d!==d) hays={d,m:new Map()};if(!hays.m.has(k)){const s=d.shows[k];hays.m.set(k,fold(`${s.venue} ${s.city} ${s.aka||''}`));}return hays.m.get(k);};
const clamp=(n,lo,hi,def)=>Number.isFinite(+n)&&n!=null?Math.min(hi,Math.max(lo,Math.floor(+n))):def;
export class Bad extends Error{}                             // message is safe to show the model

function findShows(d,q){
  q=String(q||'').toLowerCase().replace(/[’`]/g,"'").trim();
  if(!q) throw new Bad('Give a venue, city, year or date to search for.');
  const t=talk(q); q=t.rest;
  const yr=y=>y.length===2?'19'+y:y, p2=x=>x.padStart(2,'0');
  let prefix='';
  q=q.replace(/\b(19\d\d)-(\d{1,2})-(\d{1,2})\b/,(_,y,m,x)=>{prefix=`${y}-${p2(m)}-${p2(x)}`;return ' ';})
     .replace(/\b(\d{1,2})[/.-](\d{1,2})[/.-](19\d\d|\d\d)\b/,(_,m,x,y)=>{prefix=`${yr(y)}-${p2(m)}-${p2(x)}`;return ' ';});
  if(!prefix) q=q.replace(/(?:^|\s)'?(19[6-9]\d|[6-9]\d)(?=\s|$)/,(_,y)=>{prefix=yr(y)+'-';return ' ';});
  let months=null;                                   // "spring 77"; alone, "spring" stays a word
  if(prefix.length===5) q=q.replace(/\b(spring|summer|fall|autumn|winter)\b/,(_,s)=>{months=SEASON[s];return ' ';});
  const skip=new Set(['tour','era','a','grateful','dead','the','show','shows','concert','at','in','from','live','of']);
  const words=fold(q).split(' ').filter(w=>w&&!skip.has(w));
  if(!prefix&&!words.length&&!t.ranges.length) throw new Bad('Give a venue, city, year or date to search for.');
  return d.dates.filter(k=>{
    if(!k.startsWith(prefix)||t.ranges.some(([a,b])=>k<a||k>b)||(months&&!months.includes(+k.slice(5,7)))) return false;
    const h=hay(d,k); return words.every(w=>h.includes(w));
  });
}
function findSong(d,q){
  const n=norm(q); if(!n) throw new Bad('Give a song title.');
  const names=[...d.songs.keys()];
  const hit=names.filter(s=>norm(s)===n);
  return hit.length?hit:names.filter(s=>norm(s).includes(n)).sort((a,b)=>d.songs.get(b).length-d.songs.get(a).length).slice(0,5);
}
export function need(d,date){
  if(!/^\d{4}-\d{2}-\d{2}$/.test(String(date||''))) throw new Bad('date must be YYYY-MM-DD.');
  if(!Object.hasOwn(d.shows,date)){
    const t=Date.parse(date), near=Number.isNaN(t)?[]:[...d.dates].sort((a,b)=>Math.abs(Date.parse(a)-t)-Math.abs(Date.parse(b)-t)).slice(0,3).sort();
    throw new Bad(`No recorded show in the index for ${date}.`+(near.length?` Nearest: ${near.join(', ')}.`:''));
  }
  return date;
}
// The same tracks, order and names as the player: tapeTracks() in _names.js, and this tape's line in tapes.json.
let fixes=null;
const tapeFixes=(env,url)=>fixes||=env.ASSETS.fetch(new URL('/tapes.json',url)).then(r=>{if(!r.ok) throw new Error('tapes '+r.status);return r.json();}).catch(e=>{fixes=null;console.error(e&&e.message);return {};});
export async function tracksOf(id,env,url){
  const [r,fix]=await Promise.all([fetch(`https://archive.org/metadata/${id}`,{signal:AbortSignal.timeout(12000),cf:{cacheTtl:86400,cacheEverything:true}}),tapeFixes(env,url)]);
  if(!r.ok) throw new Error('archive.org '+r.status);
  return tapeTracks((await r.json()).files||[],fix[id]).map((f,i)=>{const n=cleanName(f.title);
    return {track:i+1,name:(n==='—'?`Track ${i+1}`:n).slice(0,120),length:clock(f.length),url:`https://archive.org/download/${id}/${encodeURIComponent(f.file)}`};});
}
function clock(v){                                    // Archive.org sends "06:21" or "381.4"
  if(!v||String(v).includes(':')) return String(v||'').replace(/^0(?=\d:)/,'');
  const s=Math.round(+v)||0; return s?`${Math.floor(s/60)}:${String(s%60).padStart(2,'0')}`:'';
}
// What the band played, set by set (setlists/YYYY.json, built from gdshowsdb). An early and a late show are listed one after the other.
const years=new Map();
async function setsOn(env,url,date){
  const y=date.slice(0,4); if(!/^19(6[5-9]|[78]\d|9[0-5])$/.test(y)) return null;
  if(!years.has(y)) years.set(y,env.ASSETS.fetch(new URL(`/setlists/${y}.json`,url)).then(r=>{if(!r.ok) throw new Error('setlists '+r.status);return r.json();}).catch(e=>{years.delete(y);throw e;}));
  const shows=((await years.get(y))[date]||[]).filter(s=>s.sets.length); if(!shows.length) return null;
  return {venue:shows[0].venue,city:shows[0].city,setlist:shows.flatMap((s,i)=>s.sets.map(t=>({name:(shows.length>1?`Show ${i+1}, `:'')+t.name,songs:t.songs})))};
}
const SETS_FROM='gdshowsdb by Jeff Smith and contributors (MIT), https://github.com/jefmsmit/gdshowsdb';
const setLines=s=>s.setlist?[...s.setlist.map(t=>`${t.name}: ${t.songs.map((n,i)=>n+(i<t.songs.length-1&&!n.endsWith(' >')?',':'')).join(' ')}`),`Setlist source: ${s.setlist_source}`]:[];
async function setlist(d,date,env,url){
  const sets=await setsOn(env,url,date).catch(e=>{console.error('setlists',e&&e.message);return null;});
  if(!Object.hasOwn(d.shows,date)&&sets) return {date,venue:sets.venue,city:sets.city,page_url:`${SITE}/show/${date}`,tracks:[],setlist:sets.setlist,setlist_source:SETS_FROM,notice:'There is no recording of this night in the index, so it cannot be played. The setlist is known.'};
  const show=brief(d,need(d,date)); if(sets) Object.assign(show,{setlist:sets.setlist,setlist_source:SETS_FROM});
  const essays=await essaysOn(env,url,date).catch(()=>[]); if(essays.length) show.essays=essays;
  try{return {...show,tracks:await tracksOf(d.shows[date].id,env,url)};}
  catch(e){console.error('metadata',e&&e.message);
    return {...show,tracks:[],...(sets?{}:{songs_played:d.byDate.get(date)||[]}),notice:'Archive.org did not answer, so there are no track links right now. '+(sets?'':'Songs are listed A-Z, not in the order played. ')+'The play_url may still work.'};}
}
const out=(text,data)=>({content:[{type:'text',text}],structuredContent:data});
const essayLine=s=>s.essays?'Read about this show: '+s.essays.map(e=>`"${e.title}" (${e.site}) ${e.url}`).join('; '):'';
const listOut=(head,keys,d,limit,more={})=>{
  const shows=keys.slice(0,limit).map(k=>brief(d,k));
  return out([`${head}: ${keys.length} found${keys.length>shows.length?`, showing ${shows.length}`:''}.`,...shows.map(line)].join('\n'),{...more,total:keys.length,shows});
};

// Same link format as parseMix() in index.html.
const mixUrl=(slots,name)=>`${SITE}/?mix=${slots.map(s=>s.date+':'+encodeURIComponent(s.song.replace(/~/g,' ')).replace(/%20/g,'+')).join('~')}${name?'&name='+encodeURIComponent(name).replace(/%20/g,'+'):''}`;
const secsOf=c=>String(c||'').split(':').reduce((t,x)=>t*60+ +x,0)||0;
// The longest track of that name: the song itself rather than a reprise or a fragment.
function longestTrack(ts,song){
  const q=norm(song); let hit=(ts||[]).filter(t=>t.name.split('>').some(p=>norm(p)===q));
  if(!hit.length) hit=(ts||[]).filter(t=>norm(t.name).includes(q));
  return hit.sort((x,y)=>secsOf(y.length)-secsOf(x.length))[0];
}
let lens=null;
const longest=(env,url)=>lens||=env.ASSETS.fetch(new URL('/longest.json',url)).then(r=>{if(!r.ok) throw new Error('longest '+r.status);return r.json();}).catch(e=>{lens=null;throw e;});
export async function call(name,a,{env,request,waitUntil}){
  const d=await load(env,request.url);
  const asked=k=>{if(env.DB) waitUntil(bump(env,k,[''],'agent').catch(e=>console.error('count',e&&e.message)));};
  const inYear=ks=>a.year==null?ks:ks.filter(k=>k.startsWith(a.year+'-'));
  const limit=clamp(a.limit,1,50,10);
  switch(name){
    case 'play_show':{
      let date, why='';
      if(a.date) date=need(d,a.date);
      else{
        let ks=a.query?findShows(d,a.query):d.dates;
        if(a.song){const has=new Set(d.songs.get(findSong(d,a.song)[0])||[]);ks=ks.filter(k=>has.has(k));}
        if(!ks.length) throw new Bad(`No show found${a.query?` for "${String(a.query).slice(0,100)}"`:''}${a.song?` with "${String(a.song).slice(0,100)}"`:''}.`);
        ks=concerts(d,ks); date=pick(ks); if(ks.length>1) why=`Picked at random from ${ks.length} matching shows.\n`;
      }
      const s=await setlist(d,date,env,request.url); asked(date);
      if(s.tracks.length){delete s.setlist;delete s.setlist_source;}                // the player has the tracks; keep the answer small
      let start=0, note='';
      if(a.song&&s.tracks.length){
        const n=norm(a.song), parts=t=>t.name.split('>').map(norm);
        start=s.tracks.findIndex(t=>parts(t).includes(n));
        if(start<0) start=n?s.tracks.findIndex(t=>norm(t.name).includes(n)):-1;
        if(start<0){start=0;note=` "${String(a.song).slice(0,100)}" isn't on this recording's track list, so it starts at the top.`;}
        else s.play_url+=`&track=${start+1}`;
      }
      return out(`${why}${line(s)}\nStarts on: ${s.tracks[start]?.name||'the first track'}.${note} ${s.notice||''}${s.essays?'\n'+essayLine(s):''}`.replace(/ \n/g,'\n'),{...s,start});
    }
    case 'make_mix':{
      const want=(Array.isArray(a.songs)?a.songs:[]).slice(0,15); if(!want.length) throw new Bad('Give at least one song.');
      const slots=[], missed=[];
      for(const w of want){
        const q=String(w&&w.song||'').slice(0,80), on=w&&w.date;
        const names=q.trim()?findSong(d,q):[], name=names[0], ks=name&&d.songs.get(name);
        if(!ks||(on&&!ks.includes(on))){missed.push(`"${q}"${on?` on ${String(on).slice(0,10)}`:''}`);continue;}
        slots.push({song:name,date:on||pick(concerts(d,ks))});
      }
      if(!slots.length) throw new Bad(`None of these are in the index: ${missed.join(', ')}.`);
      const days=[...new Set(slots.map(s=>s.date))], got={};
      await Promise.all(days.map(async k=>{asked(k);try{got[k]=await tracksOf(d.shows[k].id,env,request.url);}catch(e){console.error('mix',e&&e.message);}}));
      const name=String(a.name||'').slice(0,60), tracks=[];
      for(const s of slots){const t=longestTrack(got[s.date],s.song);if(t) tracks.push({...t,track:tracks.length+1,song:s.song,date:s.date,venue:d.shows[s.date].venue,city:d.shows[s.date].city});}
      const play_url=mixUrl(slots,name);
      return out([`${name||'Mix'}: ${slots.length} songs from ${days.length} night${days.length===1?'':'s'}. ${play_url}`,
        ...slots.map((s,i)=>`${i+1}. ${s.song}, ${s.date}, ${d.shows[s.date].venue}`),
        missed.length?`Not in the index: ${missed.join(', ')}.`:''].filter(Boolean).join('\n'),{mix:true,name,songs:slots,tracks,play_url,...(missed.length?{not_found:missed}:{})});
    }
    case 'every_version':{
      const name=findSong(d,a.song)[0]; if(!name) throw new Bad(`No song matches "${String(a.song).slice(0,100)}".`);
      let from=String(a.from||''), to=String(a.to||''), ks=[...d.songs.get(name)].sort(), exact=true;
      if([from,to].some(x=>x&&!/^\d{4}(-\d{2}-\d{2})?$/.test(x))) throw new Bad('from and to must be YYYY or YYYY-MM-DD.');
      const said=String(a.era||'').toLowerCase().slice(0,60).trim();
      if(said){
        const dec=said.match(/^(?:the )?(?:19)?'?([6-9])0'?s$/), {rest,ranges}=talk(said), both=(x,y)=>{if(!from||x>from) from=x;if(!to||y<to.padEnd(10,'-99')) to=y;};
        if(dec) both(`19${dec[1]}0-01-01`,`19${dec[1]}9-12-31`);
        else if(ranges.length===1&&!rest.trim()) both(...ranges[0]);
        else{const ok=new Set(findShows(d,said));ks=ks.filter(k=>ok.has(k));exact=false;}   // "spring 77", a venue: not one date range
      }
      ks=ks.filter(k=>(!from||k>=from)&&(!to||k.slice(0,to.length)<=to));
      if(!ks.length) throw new Bad(`No ${name} on tape for that time.`);
      if(a.order==='newest') ks.reverse();
      if(a.order==='random') for(let i=ks.length;i>1;){const j=Math.floor(Math.random()*i--);[ks[i],ks[j]]=[ks[j],ks[i]];}
      const title=`Every ${name}${said?`, ${String(a.era).trim()}`:''}`.slice(0,60), q=new URLSearchParams({song:name});
      if(from) q.set('from',from); if(to) q.set('to',to); if(a.order&&a.order!=='oldest') q.set('order',a.order==='newest'?'new':'random'); if(said) q.set('name',title);
      const all=ks.map(date=>({song:name,date})), play_url=exact?`${SITE}/?${q}`:mixUrl(all.slice(0,25),title), first=all.slice(0,10);
      const got=await Promise.all(first.map(async s=>{try{return await tracksOf(d.shows[s.date].id,env,request.url);}catch(e){console.error('every',e&&e.message);}}));
      const tracks=first.flatMap((s,i)=>{const t=longestTrack(got[i],name);return t?[{...t,date:s.date,venue:d.shows[s.date].venue,city:d.shows[s.date].city}]:[];}).map((t,i)=>({...t,track:i+1}));
      return out(`${title}: ${ks.length} on tape, ${ks[0]} to ${ks[ks.length-1]}. ${!exact&&ks.length>25?'The link holds the first 25: ':'Play them in a row: '}${play_url}\n`+first.map((s,i)=>`${i+1}. ${s.date}, ${d.shows[s.date].venue}`).join('\n')+(ks.length>10?`\n…and ${ks.length-10} more.`:''),
        {mix:true,name:title,total:ks.length,dates:ks,tracks,play_url});
    }
    case 'longest_versions':{
      const L=await longest(env,request.url), n=clamp(a.limit,1,10,10), name=a.song?findSong(d,a.song)[0]:null;
      if(a.song&&!L[name]) throw new Bad(`No lengths for "${String(a.song).slice(0,100)}".`);
      const rows=(name?L[name].map(x=>[name,...x]):Object.entries(L).flatMap(([k,v])=>v.map(x=>[k,...x]))).filter(r=>d.shows[r[1]]).sort((x,y)=>y[2]-x[2]).slice(0,n)
        .map(([song,date,secs,jam])=>({song,date,length:clock(secs),venue:d.shows[date].venue,city:d.shows[date].city,...(jam?{note:'probably includes the jam that followed the song'}:{})}));
      const title=name?`Longest ${name}`:'Longest jams', play_url=mixUrl(rows,title);
      return out(`${title} on tape, quiet tuning left out. Play them in a row: ${play_url}\n`+rows.map((r,i)=>`${i+1}. ${r.song} (${r.length}), ${r.date}, ${r.venue}, ${r.city}${r.note?` (${r.note})`:''}`).join('\n'),{title,versions:rows,play_url});
    }
    case 'get_setlist':{
      if(!/^\d{4}-\d{2}-\d{2}$/.test(String(a.date||''))) need(d,a.date);
      const s=await setlist(d,a.date,env,request.url); if(s.play_url) asked(a.date);
      return out([s.play_url?line(s):`${s.date}: ${[s.venue,s.city].filter(Boolean).join(', ')} ${s.page_url}`,s.notice,...setLines(s),s.setlist&&s.tracks.length?'Tracks on the recording:':'',essayLine(s),...s.tracks.map(t=>`${t.track}. ${t.name}${t.length?` (${t.length})`:''} ${t.url}`),
        ...(s.songs_played?[s.songs_played.join(', ')]:[])].filter(Boolean).join('\n'),s);
    }
    case 'find_show': return listOut(`Shows matching "${String(a.query).slice(0,100)}"`,findShows(d,a.query).filter(k=>!a.recording||(a.recording==='audience')===(d.shows[k].type==='aud')),d,limit);
    case 'search_song':{
      const names=findSong(d,a.song);
      if(!names.length) return out(`No song matching "${String(a.song).slice(0,100)}" in the index.`,{total:0,shows:[]});
      return listOut(`${names[0]}${a.year?` in ${a.year}`:''}`,inYear(d.songs.get(names[0])),d,limit,{song:names[0],song_page:songUrl(names[0]),...(names[1]?{other_matches:names.slice(1)}:{})});
    }
    case 'on_this_day':{
      const md=a.month_day||isoDay().slice(5);
      if(!/^\d{2}-\d{2}$/.test(md)) throw new Bad('month_day must be MM-DD.');
      return listOut(`Grateful Dead on ${md}`,d.dates.filter(k=>k.slice(5)===md&&!d.shows[k].other),d,50);
    }
    case 'feel_show':{
      let date, why='';
      if(a.date){if(!/^\d{4}-\d{2}-\d{2}$/.test(a.date)) need(d,a.date);date=a.date;}
      else{const ks=findShows(d,a.query);if(!ks.length) throw new Bad(`No show found for "${String(a.query).slice(0,100)}".`);date=pick(ks);if(ks.length>1) why=`Picked at random from ${ks.length} matching shows.\n`;}
      const on=Object.hasOwn(d.shows,date), f=/^19(6[5-9]|[78]\d|9[0-5])-/.test(date)?await feelOf(env,request.url,date):null;
      if(!f){if(!on) need(d,date);throw new Bad(`Too little is known about ${date} to measure it.`);}
      const sets=on?null:await setsOn(env,request.url,date), s=on?brief(d,date):{date,venue:sets?.venue||'',city:sets?.city||'',page_url:`${SITE}/show/${date}`};
      const {twin:tk,twinColors,...orb}=f, twin=tk&&d.shows[tk]?{...brief(d,tk),colors:twinColors}:null; if(on) asked(date);
      const ranked=f.numbers.some(n=>n.rank!=null), note=ranked?'Ranks run 0 to 100 against the 30 shows before and the 30 after; 50 is ordinary for the time. Jerry or Bobby runs from Bobby (0) to Jerry (100).':'Only part of this night is known, so its numbers are not ranked against full shows.';
      return out([why+(on?line(s):`${date}: ${[s.venue,s.city].filter(Boolean).join(', ')} (setlist only, no recording) ${s.page_url}`),f.feel,...f.numbers.map(n=>`${n.name}: ${n.value}${n.rank!=null?` (${n.rank} of 100)`:''}`),`The orb: ${s.page_url}`,twin?`Most like it: ${line(twin)}`:'',note].filter(Boolean).join('\n'),
        {...s,...orb,...(twin?{most_like:twin}:{}),note});
    }
    case 'match_show':{
      const want=[], said=[]; FIVE.forEach((f,i)=>{const v=String(a[f.ask]||'').toLowerCase();if(!v) return;if(v!==f.low&&v!==f.high) throw new Bad(`${f.ask} must be ${f.high} or ${f.low}.`);want.push([i,v===f.high]);said.push(f.say[+(v===f.high)]);});
      if(!a.like&&!want.length) throw new Bad('Give a night in "like", or at least one trait: show, songs, flow, comeback or singer.');
      const in_=a.query?new Set(findShows(d,a.query)):null, ok=k=>Object.hasOwn(d.shows,k)&&(!in_||in_.has(k)), n=clamp(a.limit,1,20,5), url=request.url;
      let rows=want.length?await withFeel(env,url,want,ok):null, total=rows&&rows.length, gaps=null;
      let like=String(a.like||'').slice(0,100).trim();
      if(like){
        if(!/^\d{4}-\d{2}-\d{2}$/.test(like)){
          const ks=findShows(d,like); if(ks.length!==1) throw new Bad(ks.length?`"${like}" fits ${ks.length} nights. Give one date, such as ${ks.slice(0,3).join(', ')}.`:`No show found for "${like}".`);
          like=ks[0];
        }
        const fit=rows&&new Set(rows.map(r=>r[0])); rows=await alike(env,url,like,k=>ok(k)&&(!fit||fit.has(k)));
        if(!rows){need(d,like);throw new Bad(`Only part of ${like} is known, so it can't be matched to other nights.`);}
        gaps=new Map(rows); if(fit) total=rows.length;
      }
      const shows=await Promise.all(rows.slice(0,n).map(async([k])=>{const f=await feelOf(env,url,k);return {...brief(d,k),feel:f.feel,numbers:f.numbers.map(x=>x.value),...(gaps?{gap:gaps.get(k)}:{})};}));
      const head=[like?`Nights most like ${like}`:'Nights by feel',said.length?`(${said.join(', ')})`:'',a.query?`from "${String(a.query).slice(0,100)}"`:''].filter(Boolean).join(' '), note='Each night is measured against the 30 shows before it and the 30 after, so long means long for its time.'+(gaps?' A gap of 0 would be the same on every number.':'');
      return out([`${head}${total!=null?`: ${total} found${total>shows.length?`, showing ${shows.length}`:''}`:''}.`,...shows.map(s=>`${line(s)}\n  ${s.feel?s.feel+'. ':''}${s.numbers.join('; ')}.${gaps?` Gap ${s.gap}.`:''}`),note].join('\n'),{...(total!=null?{total}:{}),...(like?{like}:{}),...(said.length?{asked:said}:{}),shows,note});
    }
    case 'dead_data':{
      const T=await tables(env,request.url), by={license:T.license,credit:T.credit}, t=T.tables.find(x=>x.table===a.table);
      if(!a.table) return out(['Open tables:',...T.tables.map(x=>`- ${x.table} (${x.rows} rows): ${x.about}. Columns: ${x.columns.join(', ')}. ${x.url}`),'Other files:',...T.files.map(f=>`- ${f.title}: ${f.about}. ${f.url}`),`License: ${T.license}. Credit: ${T.credit}`].join('\n'),{tables:T.tables,files:T.files,...by});
      if(!t) throw new Bad(`No table called "${String(a.table).slice(0,40)}". There are: ${T.tables.map(x=>x.table).join(', ')}.`);
      if(a.sort&&!t.columns.includes(a.sort)) throw new Bad(`${t.table} has no column "${String(a.sort).slice(0,40)}". Its columns: ${t.columns.join(', ')}.`);
      const n=clamp(a.limit,1,200,10), skip=clamp(a.offset,0,1e6,0), r=await rows(env,request.url,t,{find:String(a.find||'').slice(0,100),year:a.year,sort:a.sort,desc:a.order!=='low',limit:n,offset:skip});
      return out([`${t.title}: ${r.total} rows match${r.rows.length<r.total?`, showing ${r.rows.length?`${skip+1} to ${skip+r.rows.length}`:'none'}`:''}. ${t.about}.`,t.columns.join(' | '),...r.rows.map(x=>x.join(' | ')),`Whole table: ${t.url}. Credit: ${T.credit}`].join('\n'),{table:t.table,about:t.about,columns:t.columns,rows:r.rows,total:r.total,url:t.url,...by});
    }
    case 'random_show':{
      const ks=inYear(d.dates); if(!ks.length) throw new Bad('No shows for that year. The range is 1965-1995.');
      const s=brief(d,pick(concerts(d,ks))); return out(line(s),s);
    }
    case 'dead_history':{
      const q=String(a.query||'').slice(0,200); if(!q.trim()) throw new Bad('Give a topic or question.');
      const subject=norm(q), name=[...d.songs.keys()].find(s=>norm(s)===subject);
      const found=await searchHistory(env,request.url,q,name);
      const essays=await essaysAbout(env,request.url,q);
      const ks=name?d.songs.get(name):null;
      const song=ks&&{name,song_page:songUrl(name),shows_in_index:ks.length,first_in_index:ks[0],last_in_index:ks[ks.length-1]};
      return out([...found.map(f=>`## ${f.title}\n${f.text}${f.page?`\nRead it with the shows linked: ${f.page}`:''}\nSource: ${f.source}, ${f.url} (${f.license}${f.excerpt?', excerpt':''})`),
        found.length?'':`Nothing in the history index matches "${q}".`,
        song?`On Dial-A-Dead: ${song.name} is on ${ks.length} indexed shows, ${song.first_in_index} to ${song.last_in_index}.`:'',
        essays.length?'Essays on this: '+essays.map(e=>`"${e.title}" (${e.site}) ${e.url}`).join('; '):'',
        'More reading: '+READING.map(r=>`${r.name} (${r.about}) ${r.url}`).join('; ')].filter(Boolean).join('\n\n'),{articles:found,...(song?{song}:{}),essays,more_reading:READING});
    }
    case 'dead_connections':{
      const topic=String(a.topic||'').trim(), to=String(a.to||'').trim(); if(!topic) throw new Bad('Give a person, song, venue, record or date.');
      const c=await connect(env,request.url,d,topic,to,limit,k=>brief(d,k));
      if(c.missing) throw new Bad(`Nothing in Dead Connections matches "${String(c.missing).slice(0,100)}". Try a name, a song title, a venue or a date.`);
      const names=a=>a.map(r=>`${r.title}${r.url?` ${r.url}`:''}`).join('; '), src=n=>n.source?`Source: ${n.source.site}, ${n.source.url} (${n.source.license}, excerpt)`:'';
      if(to) return out([`${c.from.title} and ${c.to.title}: ${c.shared_nights_total} shared nights on tape${c.linked?', and their stories link to each other':''}.`,
        `Compared ${c.from.title} (${c.from.nights_total} nights ${c.from.nights_are}) with ${c.to.title} (${c.to.nights_total} nights ${c.to.nights_are}).`,...c.shared_nights.map(line),
        c.shared_topics.length?'Both connect to: '+names(c.shared_topics):'',`Pages: ${c.from.url} and ${c.to.url}`].filter(Boolean).join('\n'),c);
      return out([`## ${c.title} (${c.kind})`,c.about||'',src(c),`${c.nights_total} ${c.nights_total===1?'night':'nights'} ${c.nights_are}.${c.nights_shown?` Listed here: ${c.nights_shown}.`:''}`,...c.nights.map(line),
        c.related.length?'Connected: '+names(c.related):'',c.songs.length?`${c.kind==='night'?'Songs that night, A-Z':'Played there most'}: ${c.songs.map(s=>s.title).join(', ')}`:'',
        c.essays.length?'Essays: '+c.essays.map(e=>`"${e.title}" (${e.site}) ${e.url}`).join('; '):'',c.other_matches?'Also by that name: '+names(c.other_matches):'',`Page: ${c.url}`].filter(Boolean).join('\n'),c);
    }
    case 'listening_chart':{
      const c=await charts(env,d,clamp(a.days,1,90,7)).catch(e=>{console.error('charts',e&&e.message);return null;});
      if(!c) throw new Bad('The listening chart is not available right now.');
      return out([`Last ${c.days} days on Dial-A-Dead. ${c.note}`,'Shows:',...(c.shows.length?c.shows.slice(0,10).map((s,i)=>`${i+1}. ${s.date} ${s.venue}: ${s.plays} plays (previous period ${s.previous}) ${s.url}`):['none yet']),
        'Songs:',...(c.songs.length?c.songs.slice(0,10).map((s,i)=>`${i+1}. ${s.song}: ${s.plays} plays (previous period ${s.previous}), ${s.finished_pct}% finished`):['none yet'])].join('\n'),c);
    }
  }
}

// ── Protocol ──────────────────────────────────────────────────────────────────
class Rpc extends Error{constructor(code,msg,status=200,data){super(msg);Object.assign(this,{code,status,data});}}
const tally=({env,waitUntil},name,failed)=>{if(env.DB) waitUntil(bumpTool(env,name,failed).catch(e=>console.error('tally',e&&e.message)));};
async function handle(m,ctx,lean){
  const p=m.params||{};
  if(lean) switch(m.method){                          // /mcp/lean: its own short list, nothing else to load
    case 'server/discover': return {supportedVersions:[MODERN,...LEGACY],capabilities:{tools:{}},instructions:lean.instructions,ttlMs:300000,cacheScope:'public'};
    case 'initialize': return {protocolVersion:LEGACY.includes(p.protocolVersion)?p.protocolVersion:LEGACY[0],capabilities:{tools:{}},serverInfo:lean.info,instructions:lean.instructions};
    case 'ping': return {};
    case 'tools/list': return {tools:lean.tools,ttlMs:300000,cacheScope:'public'};
    case 'tools/call':
      if(!lean.tools.some(t=>t.name===p.name)) throw new Rpc(-32602,'Unknown tool');
      return lean.run(p.name,p.arguments&&typeof p.arguments==='object'?p.arguments:{},ctx);
    default: throw new Rpc(-32601,'Method not found',404);
  }
  switch(m.method){
    case 'server/discover': return {supportedVersions:[MODERN,...LEGACY],capabilities:CAPS,instructions:INSTRUCTIONS,ttlMs:300000,cacheScope:'public'};
    case 'initialize': return {protocolVersion:LEGACY.includes(p.protocolVersion)?p.protocolVersion:LEGACY[0],capabilities:CAPS,serverInfo:INFO,instructions:INSTRUCTIONS};
    case 'ping': return {};
    case 'tools/list': return {tools:TOOLS,ttlMs:300000,cacheScope:'public'};
    case 'resources/list': return {resources:[...(await tables(ctx.env,ctx.request.url)).tables.filter(t=>t.table!=='performances').map(t=>({uri:t.url,name:t.table,title:t.title,description:t.about,mimeType:'text/csv'})),{uri:UI,name:'player',title:'Dial-A-Dead player',mimeType:UI_MIME},{uri:ORB,name:'orb',title:'Dial-A-Dead orb',mimeType:UI_MIME}],ttlMs:300000,cacheScope:'public'};
    case 'resources/templates/list': return {resourceTemplates:[],ttlMs:300000,cacheScope:'public'};
    case 'resources/read':{
      const csv=(await tables(ctx.env,ctx.request.url)).tables.find(t=>t.url===p.uri);
      if(csv) return {contents:[{uri:p.uri,mimeType:'text/csv',text:await csvText(ctx.env,ctx.request.url,csv.table)}],ttlMs:300000,cacheScope:'public'};
      const orb=p.uri===ORB; if(p.uri!==UI&&!orb) throw new Rpc(-32602,'Resource not found');
      const origin=new URL(ctx.request.url).origin;
      const r=await ctx.env.ASSETS.fetch(new URL(orb?'/mcp-orb':'/mcp-player',origin)); if(!r.ok) throw new Error('player '+r.status);
      return {contents:[{uri:p.uri,mimeType:UI_MIME,text:(await r.text()).replace('__ORIGIN__',origin),
        _meta:{ui:{csp:orb?{connectDomains:[],resourceDomains:[]}:{connectDomains:[origin],resourceDomains:['https://archive.org','https://*.archive.org']},prefersBorder:false},'openai/widgetDomain':SITE}}],ttlMs:300000,cacheScope:'public'};
    }
    case 'prompts/list': return {prompts:PROMPTS.map(({text,...x})=>x),ttlMs:300000,cacheScope:'public'};
    case 'prompts/get':{
      const w=PROMPTS.find(x=>x.name===p.name); if(!w) throw new Rpc(-32602,'Unknown prompt');
      const a={}; for(const x of w.arguments){const v=p.arguments&&p.arguments[x.name];if(v!=null&&String(v).trim()) a[x.name]=String(v).trim().slice(0,100);else if(x.required) throw new Rpc(-32602,`Missing argument: ${x.name}`);}
      tally(ctx,'prompt:'+w.name);
      return {description:w.description,messages:[{role:'user',content:{type:'text',text:w.text(a)}}]};
    }
    case 'tools/call':{
      if(!TOOLS.some(t=>t.name===p.name)) throw new Rpc(-32602,'Unknown tool');
      const a=p.arguments&&typeof p.arguments==='object'?p.arguments:{};
      try{const r=await call(p.name,a,ctx);tally(ctx,p.name);return r;}
      catch(e){tally(ctx,p.name,true);if(!(e instanceof Bad)) throw e;return {content:[{type:'text',text:e.message}],isError:true};}
    }
  }
  throw new Rpc(-32601,'Method not found',404);
}
function checkModern(m,h){
  const v=m.params._meta['io.modelcontextprotocol/protocolVersion'];
  if(v!==MODERN) throw new Rpc(-32022,'Unsupported protocol version',400,{supported:[MODERN,...LEGACY],requested:v});
  const want={'MCP-Protocol-Version':v,'Mcp-Method':m.method};
  if(['tools/call','resources/read','prompts/get'].includes(m.method)) want['Mcp-Name']=m.params.name??m.params.uri;
  for(const k in want){
    let got=h.get(k); const b=got&&got.match(/^=\?base64\?(.*)\?=$/i);
    if(b) try{got=new TextDecoder().decode(Uint8Array.from(atob(b[1]),c=>c.charCodeAt(0)));}catch(e){got=null;}
    if(got!==want[k]) throw new Rpc(-32020,`Header mismatch: ${k} is missing or does not match the request body`,400);
  }
}
export const onRequest=ctx=>serve(ctx);
export async function serve(ctx,lean){
  const {request}=ctx;
  if(request.method==='OPTIONS') return new Response(null,{status:204,headers:CORS});
  // A person who opens the address in a browser gets the how-to page.
  if(request.method==='GET'&&/text\/html/.test(request.headers.get('Accept')||'')) return Response.redirect(new URL(lean?'/agents#lean':'/agents',request.url),302);
  if(request.method!=='POST') return json({error:`This is an MCP server: POST JSON-RPC here. How to connect: ${SITE}/agents`},405,{Allow:'POST, OPTIONS'});
  // Any Origin is fine: everything here is public and read-only, and there is no
  // login or cookie another site could borrow.
  let m;
  try{const t=await request.text();if(t.length>65536) throw 0;m=JSON.parse(t);}catch(e){return json({jsonrpc:'2.0',id:null,error:{code:-32700,message:'Parse error'}},400);}
  if(!m||typeof m!=='object'||Array.isArray(m)||m.jsonrpc!=='2.0'||typeof m.method!=='string') return json({jsonrpc:'2.0',id:null,error:{code:-32600,message:'Send one JSON-RPC request per POST'}},400);
  if(m.id===undefined) return new Response(null,{status:202,headers:CORS});
  const modern=!!m.params?._meta?.['io.modelcontextprotocol/protocolVersion'];
  try{
    if(modern) checkModern(m,request.headers);
    const r=await handle(m,ctx,lean);
    return json({jsonrpc:'2.0',id:m.id,result:modern?{resultType:'complete',...r,_meta:{'io.modelcontextprotocol/serverInfo':lean?lean.info:INFO}}:r});
  }catch(e){
    if(!(e instanceof Rpc)){console.error('mcp',e&&e.stack);e=new Rpc(-32603,'Internal error');}
    return json({jsonrpc:'2.0',id:m.id,error:{code:e.code,message:e.message,...(e.data?{data:e.data}:{})}},modern||e.status!==404?e.status:200);
  }
}
