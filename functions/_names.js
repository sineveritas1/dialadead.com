// Copied verbatim from index.html (cleanName … canonSong) so tool answers show the
// same song titles as the player. Change one, change the other.
function cleanName(raw){
  if(!raw) return '—';
  let s=raw;
  // Strip audio extension
  s=s.replace(/\.(mp3|flac|shn|ogg|wav)$/i,'');
  // Strip bitrate suffixes
  s=s.replace(/[._](64|128|192|256|320)k?b?$/i,'').replace(/_vbr$/i,'');
  // Strip trailing dot-chained encoding tags e.g. .sbeok.shnf.shntool.md5
  s=s.replace(/(\.(sbeok|shnf|shntool|shn|flac\d*|md5|st5|sbd|aud|matrix|vbr))+$/gi,'');
  // Strip full GD prefix including arbitrary mid-path tokens
  // handles: gd82-08-08d1t01, gd1982-08-08.sbd.miller.31175.sbeok.d1t01, etc.
  s=s.replace(/^gd\d{2,4}[.\-]\d{2}[.\-]\d{2}(\.[a-z0-9]+)*[\s._\-]*(d\d+)?(s\d+)?t\d+[._\-\s]*/i,'');
  // Same prefix but with a bare track number instead of a t01-style code, and
  // any separator (or none) between the date parts. Covers the very common
  // "gd84-04-30 02 Iko Iko" title style and run-together "Gd84-04-3002IkoIko".
  // Kept as a separate pass on purpose: folding it into the rule above lets the
  // greedy (\.[a-z0-9]+)* arm swallow the song name when the track code is
  // optional, which blanks names like "...sbeok.d2t03.Truckin".
  s=s.replace(/^gd[\s._-]*\d{2,4}[.\-\s_]?\d{2}[.\-\s_]?\d{2}[\s._\-]*(?:(?:[ds]\d+)?t?\d{1,3})?[\s._\-]*/i,'');
  // Strip GratefulDead full-name prefix only when a song name (letter) follows the track code
  // e.g. GratefulDead1994-06-18s1t01-DarkStarReprise → "DarkStarReprise"
  s=s.replace(/^grateful[\s._-]*dead[\s\d._-]*(s\d+)?(t\d+)?[\s._-]*(?=[a-zA-Z])/i,'');
  // Fallback: strip just GratefulDead+date when no song name follows (avoids eating everything)
  s=s.replace(/^grateful[\s._-]*dead[\s\d._-]+/i,'');
  // Strip remaining disc/set/track prefix: .d1t02, s2t03, t04, s1t01
  s=s.replace(/^\.?(d\d+)?(s\d+)?t\d+[._\-\s]*/i,'');
  // Strip standalone leading track numbers: "01 " or "01-" or "01."
  s=s.replace(/^\d{1,3}[._\-\s]+/,'');
  // Strip inline technical/encoding tags
  s=s.replace(/\b(sbeok|shnf|shntool|shn|flac\d*|sbd|aud|matrix|remaster(ed)?|stereo|mono|set\d+|disc\d+|d\d+)\b/gi,'');
  // Strip large standalone numeric IDs (archive record numbers like 31175)
  s=s.replace(/\b\d{4,}\b/g,' ');
  // Normalize transition arrows
  s=s.replace(/\s*->\s*/g,' > ');
  // Convert dots, underscores, hyphens to spaces
  s=s.replace(/[._\-]+/g,' ');
  // Clean whitespace
  s=s.replace(/\s+/g,' ').trim();
  // Strip leading/trailing stray punctuation (orphaned > . - etc)
  s=s.replace(/^[^a-zA-Z0-9(]+|[^a-zA-Z0-9'")]+$/g,'').trim();
  // Split run-together CamelCase, but only when nothing is spaced already —
  // taper filenames often carry the song as one token (IkoIko, MyBrotherEsau).
  if(s&&!/\s/.test(s)&&/[a-z][A-Z]/.test(s)) s=s.replace(/([a-z])([A-Z])/g,'$1 $2');
  // Title-case if all lowercase
  if(s&&s===s.toLowerCase()) s=s.replace(/\b\w/g,c=>c.toUpperCase());
  // Normalize to canonical Grateful Dead song titles when we recognize the track
  s=canonSong(s);
  return s||'—';
}
// ── Canonical song-title normalizer ────────────────────────────────────────────
// Maps the messy filename spellings Archive.org taping crews use to the proper
// song title. Matches whole cleaned track names (single songs, not medleys).
const SONG_CANON=(()=>{
  const norm=x=>x.toLowerCase().replace(/[^a-z0-9]/g,'');
  const names=["Truckin'","Sugar Magnolia","Scarlet Begonias","Fire on the Mountain",
    "Casey Jones","Ripple","Friend of the Devil","Uncle John's Band","Playing in the Band",
    "Dark Star","St. Stephen","The Other One","Not Fade Away","Good Lovin'","Bertha",
    "Jack Straw","Tennessee Jed","Ramble On Rose","Brown-Eyed Women","Cumberland Blues",
    "China Cat Sunflower","I Know You Rider","Eyes of the World","Estimated Prophet",
    "Terrapin Station","He's Gone","Wharf Rat","Deal","Loser","Candyman","Sugaree",
    "Mississippi Half-Step","Cassidy","Row Jimmy","Franklin's Tower","The Music Never Stopped",
    "Shakedown Street","Touch of Grey","Throwing Stones","Morning Dew","Around and Around",
    "Johnny B. Goode","U.S. Blues","One More Saturday Night","Turn On Your Love Light",
    "Goin' Down the Road Feeling Bad","El Paso","Me and My Uncle","Big River","Mama Tried",
    "Deep Elem Blues","Cold Rain and Snow","Bird Song","Box of Rain","Attics of My Life",
    "Black Peter","Standing on the Moon","Stella Blue","Comes a Time","Help on the Way",
    "Slipknot!","Weather Report Suite","China Doll","Brokedown Palace","Might as Well",
    "Feel Like a Stranger","Hell in a Bucket","West L.A. Fadeaway","Althea","Alabama Getaway",
    "Samson and Delilah","New Speedway Boogie","Dire Wolf","Cosmic Charlie","The Wheel",
    "Dupree's Diamond Blues","Jack-A-Roe","Peggy-O","Sing Me Back Home","Tomorrow Is Forever",
    "Drums","Space","Birdsong","Playing in the Band Reprise"];
  const map={};
  names.forEach(n=>map[norm(n)]=n);
  Object.assign(map,{
    gdtrfb:"Goin' Down the Road Feeling Bad",
    goingdowntheroadfeelingbad:"Goin' Down the Road Feeling Bad",
    nfa:"Not Fade Away", ujb:"Uncle John's Band", fotm:"Fire on the Mountain",
    ststephen:"St. Stephen", saintstephen:"St. Stephen", usblues:"U.S. Blues",
    playin:"Playing in the Band", playinintheband:"Playing in the Band",
    lovelight:"Turn On Your Love Light", loveligh:"Turn On Your Love Light",
    goodloving:"Good Lovin'", theotherone:"The Other One", wheel:"The Wheel",
    jbgoode:"Johnny B. Goode", chinacat:"China Cat Sunflower", ikyr:"I Know You Rider"
  });
  return map;
})();
function canonSong(s){
  const key=String(s).toLowerCase().replace(/[^a-z0-9]/g,'');
  return SONG_CANON[key]||s;
}
export {cleanName};
