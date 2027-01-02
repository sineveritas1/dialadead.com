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
  // Strip notes about the tape at the end: "[tape flip patched]", "{8:25.46}", "*(SBD only)"
  s=s.replace(/(\S)\s*(?:[[{][^\]}]*[\]}]|\*+\s*\([^)]*\))(?=\s*(?:-?>\s*)?$)/,'$1');
  // Strip inline technical/encoding tags
  s=s.replace(/\b(sbeok|shnf|shntool|shn|flac\d*|sbd|aud|matrix|remaster(ed)?|stereo|mono|set\d+|disc\d+|d\d+)\b/gi,'');
  // Strip large standalone numeric IDs (archive record numbers like 31175)
  s=s.replace(/(\/)?\b\d{4,}\b/g,(m,a)=>a?m:' ');   // not the year of a date: "(09/22/1993)"
  s=s.replace(/\(\s*\)/g,'');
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
// One line per song: proper title=other spellings. Capitals, punctuation and "&" for
// "and" need no entry. Matches whole cleaned track names (single songs, not medleys).
// build_songs.py reads this table too, so the index and the setlists agree.
const SONG_CANON=(()=>{
  const map={};
  `
A Voice from on High
Acid Test Graduation Announcement
Alabama Getaway=alabama getawy
All Along the Watchtower
Alligator
Althea
And We Bid You Goodnight=we bid you goodnight|we bid you good night|and we bid you good night|bid you goodnight|we bid you a good night
Around and Around=around and arond|around n' around|round and round
Attics of My Life
Baba O'Riley=baba o'reilly
Baby What You Want Me to Do
Ballad of a Thin Man
Ballad of Casey Jones
Banana Boat Song (Day-O)=banana boat song|day o
Barbed Wire Whipping Party
Beat It On Down the Line=biodtl|beat it down the line|beait it on down the line
Beer Barrel Polka=beer barrel polka tuning
Believe It or Not=beleive it or not
Bertha
Big Boss Man
Big Boy Pete
Big Railroad Blues=big railraod blues|big rxr blues
Big River
Bird Song
Black Muddy River
Black Peter=the harrisburg black peter
Black Queen
Black Throated Wind
Blackbird
Blow Away=blw away
Blue Suede Shoes
Blues for Allah
Born Cross-Eyed
Box of Rain
Broken Arrow
Brokedown Palace
Brown-Eyed Handsome Man
Brown-Eyed Women=brown eyed woman|bown eyed women|youbrown eyed women|be women
Built to Last
C.C. Rider=see see rider
California Earthquake
Candyman
Cardboard Cowboy
Casey Jones=casy jones
Cassidy
Caution (Do Not Stop on Tracks)=caution|caution do not step on tracks|do not stop on tracks|caution (do not stop on the tracks)
Caution Jam=caution do not step on tracks jam
Childhood's End
Chimes of Freedom
China Cat Sunflower=china cat
China Cat Sunflower Jam=china cat jam
China Doll
Chinatown Shuffle
Clementine
Cold Jordan=cold jordon
Cold Rain and Snow
Comes a Time=come a time
Corrina=corinna
Cosmic Charlie=casmic charlie
Crazy Fingers
Cream Puff War
Cryptical Envelopment=cryptical envelopement|cryptical
Cryptical Envelopment Reprise=cryptical reprise
Cumberland Blues=cumberlabd blues|cumberlnd blues|cumberland
Dancing in the Street=dancin in the streets|dancin in the street|dancing in the streets
Dark Hollow
Dark Star
Day Tripper
Days Between=the days between
Deal
Dear Mr. Fantasy=mr fantasy
Death Don't Have No Mercy=death don't have mercy
Deep Elem Blues=deep elementary blues|deep ellum blues|deep elum blues|deep elem
Desolation Row=desoltaion row
Dire Wolf
Doin' That Rag=doing that rag
Don't Ease Me In
Don't Need Love=i dont need love
Down in the Bottom=down on the bottom
Drums=drums continued|drumz|drums bass|rhythm devils
Dupree's Diamond Blues
Early Morning Rain
Easy Answers
Easy to Love You
Easy Wind
El Paso
Estimated Prophet=estimated|esimated prophet|estimatd prophet|estimate prophet|estimated prophent
Eternity
Eyes of the World=eyes|eye of the world|eyes of the word
Far from Me
Feedback
Feel Like a Stranger=feel like a stanger|stranger|feels like a stranger|fell like a stranger
Fire on the Mountain=fire|fotm
Foolish Heart=foolsih heart
Franklin's Tower=franklins|frankin's tower
Friend of the Devil=fotd
From the Heart of Me=heart of me
Funiculi Funicula=finiculi finicula|funicili funicula|funiculi finicula
Gimme Some Lovin'=gimmie some lovin|gimme some lovinl|gimmee some lovin'
Gloria
Goin' Down the Road Feeling Bad=gdtrfb|going down the road feeling bad|goin down the road feelin bad|going down the road feelin bad|goin down the road|going down the road|goin' down the road fellin' bad|goin' down the hroad feelin' bad
Good Golly Miss Molly
Good Lovin'=good loving|good lobin'|gool lovin'
Good Morning Little Schoolgirl=good morning little school girl|schoolgirl|good mornin' little schoolgirl|good morning, lil' school girl
Gotta Serve Somebody
Greatest Story Ever Told=greatest story|the greatest story ever told
Green, Green Grass of Home
Hard to Handle
He Was a Friend of Mine=he was a friend
He's Gone
Heaven Help the Fool
Hell in a Bucket
Help on the Way=help|help is on the way
Here Comes Sunshine=her comes sunshine
Hey Bo Diddley=bo diddley
Hey Jude
Hey Jude Reprise=hey jude finale|hey jude refrain
Hey Little One
Hey Pocky Way=hey pocky a way|hey pockey way
Hide Away
High Time=high times
How Long Blues=how long how long blues
I Ain't Superstitious=i aint superstitous|i ain' superstitious
I Fought the Law
I Just Want to Make Love to You
I Know You Rider=ikyr|i know your rider
I Need a Miracle=miracle
I Second That Emotion=second that emotion
I Want to Tell You
I Want You
I Will Take You Home
I'll Be Your Baby Tonight
I'm a Hog for You Baby=hog for you baby
I'm a King Bee=king bee
I'm a Man
I'm a Road Runner=im a road runner|road runner
I've Been All Around This World=all around this world|been all around this world
If I Had the World to Give
If the Shoe Fits=is the shoe fits
Iko Iko=iko iko 1|aiko aiko|aiko
In the Midnight Hour=midnight hour
It Hurts Me Too=hurts me too
It Must Have Been the Roses=must have been the roses|it must of been the roses|it must've been the roses
It Takes a Lot to Laugh, It Takes a Train to Cry=it takes a lot to laugh
It's a Man's Man's Man's World=its a mans world|its a mans mans world
It's a Sin=i know its a sin
It's All Over Now=all over now
It's All Over Now, Baby Blue=baby blue|it's all ove now baby blue
It's All Too Much=all too much
Jack-A-Roe=jack a row
Jack Straw
Joey
John Brown
Johnny B. Goode=jb goode|johnnie b goode|jounny b goode
Just a Little Light=a little light
Just Like Tom Thumb's Blues=tom thumbs blues|just like tom thumb blues|tom thumb blues
Kansas City
Katie Mae
Keep On Growing
Keep Your Day Job=day job
Knockin' on Heaven's Door=knocking on heavens door
King Solomon's Marbles
La Bamba
Lazy Lightnin'=lazy lightning|lazy lightening
Lazy River Road
Let It Grow=let grow
Let Me In
Let Me Sing Your Blues Away=sing your blues away
Let the Good Times Roll=good times
Liberty
Lindy
Little Red Rooster
Little Sadie
Long Black Limousine
Looks Like Rain=look like rain
Loose Lucy
Loser
Lost Sailor
Louie Louie
Lucy in the Sky with Diamonds
Maggie's Farm
Mama Tried
Man of Peace
Man Smart (Woman Smarter)=women are smarter|woman are smarter|man smart women smarter|man smart womans smarter|woman smarter|the women are smarter
Mason's Children
Matilda=mathilda
Me and Bobby McGee=bobby mcgee
Me and My Uncle
Mexicali Blues=mexicali|mexacali blues|mexicala blues|mexicalli blues
Might as Well
Mind Left Body Jam
Mindbender
Mission in the Rain
Mississippi Half-Step=mississippi half step uptown toodeloo|mississippi half step uptown toodleoo|mississippi half step uptown toodleloo|mississippi half step uptown toodle oo|half step|mississipi half step|mississppi half step|mississippi 1/2 step|mississippi 1/2 step uptown toodeloo|mississippi half step toodleoo|mississippi half step uptown toodeeloo|mississippi half step uptown toodlelo
Mona
Money Money
Monkey and the Engineer=the monkey and the engineer
Morning Dew=moring dew|mourning dew
Mountain Jam
Mountains of the Moon
Mr. Charlie=mister charlie
My Brother Esau=brother esau|brother essau|my brother essau
Never Trust a Woman=good times blues|never trust a women
New Minglewood Blues=minglewood blues|minglewood|all new minglewood blues|new new minglewood blues|minglewod blues|minglewood blue|new new minglewood vlues
New Orleans
New Potato Caboose
New Speedway Boogie
Next Time You See Me
Nobody's Fault But Mine=nobodys fault
Nobody's Fault But Mine Jam=nobodys fault jam|nobodys jam
Not Fade Away=nfa|not fad away|not fade away reprise
Oh Babe It Ain't No Lie=babe it aint no lie|aint no lie
Oh Boy
Ollin Arageed=ollin arrageed
On the Road Again
One Kind Favor
One More Saturday Night=one more saturday|saturday night
Operator
Passenger
Peggy-O
Picasso Moon=picaso moon
Playing in the Band=playin|playin in the band|playin' in teh band
Playing in the Band Jam=playin in the band jam|playin jam|playing jam
Playing in the Band Reprise=playin reprise|playing reprise|playin in the band reprise
Prisoner Blues
Promised Land=the promised land|promised lan
Queen Jane Approximately
Rain
Ramble On Rose=ramblin' rose
Revolution
Reuben and Cherise=rubin and cherise
Rip It Up
Ripple
Rockin' Pneumonia=rockin pneumonia and the boogie woogie flu
Rosalie McFall
Rosemary
Row Jimmy=row jimmmy
Run Rudolph Run
Saint of Circumstance=st of circumstance|saint of circumastance
Salt Lake City
Samba in the Rain=samba on the rain
Samson and Delilah=sampson and delilah|samson and deliah
Satisfaction=i can't get no satisfaction
Saw Mill
Scarlet Begonias=scarlet|scarlet begoinais|scarlet begonia
Searchin'
Seasons of My Heart=seasons|season of my heart
Seastones=phil and ned
Shakedown Street=shakedown
She Belongs to Me
She's Mine
Ship of Fools
Silver Threads and Golden Needles=silver threads
Simple Twist of Fate
Sing Me Back Home
Sitting on Top of the World=sittin on top of the world
Slewfoot=ol slewfoot
Slipknot!=slipnot|slip
Slow Train
Smokestack Lightning=smokestack lightnin
So Many Roads
Space=more space|the other one space|space jam|sapce
Spanish Jam=spainish jam
Spoonful
St. Stephen=saint stephen
St. Stephen Jam
Stagger Lee
Stander on the Mountain
Standing on the Corner=standin' on the corner
Standing on the Moon
Stealin'
Stella Blue=steila blue
Stronger Than Dirt=stronger than dirt or milkin the turkey
Stuck Inside of Mobile with the Memphis Blues Again=memphis blues|memphis blues again|stuck in mobile with the memphis blues again|stuck inside a mobile with the memphis blues again|stuck inside of mobile with
Sugar Magnolia=sugar magnalia|sugar mag
Sugaree
Sunrise
Sunshine Daydream=sushine daydream
Supplication=supplictaion
Swing Low, Sweet Chariot
Take Me to the River
Tell It to Me
Tell Mama
Tennessee Jed=tennesse jed|tenessee jed|tennennesse jed|tennesee jed
Terrapin Station=terrapin|teerrapin station
That Would Be Something
That's It for the Other One
The Eleven
The Golden Road (To Unlimited Devotion)=golden road|the golden road|golden road to unlimited devotion
The Frozen Logger=frozen logger
The Last Time=last time
The Main Ten=the main ten jam|main ten
The Mighty Quinn (Quinn the Eskimo)=the mighty quinn|quinn the eskimo|mighty quinn|the might quinn
The Music Never Stopped=music never stopped|the music never stops
The Other One=other one|th other one
The Other One Jam=other one jam
The Race Is On
The Rub
The Same Thing=same thing
The Seven
The Stranger (Two Souls in Communion)=two souls in communion|two souls
The Times They Are A-Changin'
The Valley Road=valley road
The Weight
The Wheel=wheel
They Love Each Other=they love eachother|the love each other
Thirty Days
Throwing Stones=throwin stones|thorwing stones|throwin' stone|throwing stons|throwning stones|trowing stones
Till the Morning Comes
To Lay Me Down
Tomorrow Is Forever=tommorrow is forever
Tomorrow Never Knows
Tons of Steel
Touch of Grey=touch of gray|toucj of grey
Truckin'=trucking
Turn On Your Love Light=lovelight|turn on your lovelight 1|loveligh
Turn On Your Love Light Jam
U.S. Blues
Unbroken Chain
Uncle John's Band=ujb|unlce john's band
Victim or the Crime
Viola Lee Blues
Visions of Johanna
Wake Up Little Susie=wake up little suzie
Walking the Dog=walkin the dog
Walkin' Blues=walking blues
Wang Dang Doodle
Wave That Flag
Wave to the Wind
Way to Go Home=long way to go home|way to go
We Can Run=we can run but we cant hide
Weather Report Suite
Weather Report Suite Part 1=wrs part 1|weather report suite part i|weather report suite part one
Weather Report Suite Prelude=weather report prelude|wrs prelude|weather repost suite prelude
Werewolves of London=werewolves in london
West L.A. Fadeaway
Wharf Rat
What's Going On
What's Become of the Baby
When I Paint My Masterpiece=masterpiece|when i paint my materpiece
When Push Comes to Shove=when puch comes to shove
Who Do You Love
Why Don't We Do It in the Road
William Tell
Willie and the Hand Jive=hand jive
Winin' Boy Blues
Workingman's Blues=workin man blues|workingman blues
You Ain't Woman Enough
You Don't Have to Ask
You Don't Love Me
You See a Broken Heart
You Win Again
Bid You Goodnight Jam=we bid you goodnight jam
Dark Star Jam=dark sta jam
Darlin' Corey=darling corey
Goodnight Irene=goodnite irene
`.trim().split('\n').forEach(l=>{const [n,a]=l.split('=');[n,...(a||'').split('|')].forEach(x=>{const k=rawKey(x);if(k) map[k]=n;});});
  return map;
})();
function rawKey(s){return String(s).toLowerCase().replace(/&/g,'and').replace(/[^a-z0-9]/g,'');}
function canonSong(s){
  s=String(s).replace(/^(e\d?|encore)\s*:\s*/i,'');   // "E: U.S. Blues"
  if(s.includes('>')) return s;   // "X > Jam" is two things
  const of=x=>{const k=rawKey(x);return Object.hasOwn(SONG_CANON,k)?SONG_CANON[k]:'';};
  return of(s)||of(s.replace(/(?:\s*(?:\((?:\d+|cut|fades?(?: out)?|static|e|encore|tape|declicked|bad mix|\s?badly cut|cont|with janis joplin|\d+:\d+|\d+ beats)\)|\/\d?)|[a-z]\d\d)$/i,m=>/^[a-z]/i.test(m)?m[0]:''))||s;   // "Casey Jones (cut)", "Viola Lee Blues01"
}
// ── A recording's tracks in order, with the right names ───────────────────────
// MP3s only, best quality, one per track. Archive.org sometimes puts the wrong title on an MP3 while the file it was made from has the right one, so that one wins (5/17/77).
// Names with one shape ("d1t1", "d1t10") sort as numbers, or song 10 plays second (5/22/77). fix is this tape's line in tapes.json (build_tapes.py): order, encores saved for last, names.
function tapeTracks(files,fix){
  fix=fix||{}; const drop=fix.drop||[], name=fix.name||{}, last=fix.last||[], by={}; files.forEach(f=>{by[f.name]=f;});
  const all=files.filter(f=>/\.mp3$/i.test(f.name)&&!drop.includes(f.name)), hi=all.filter(f=>!/[._](64|128)kb?\.mp3$/i.test(f.name)&&!/_vbr\.mp3$/i.test(f.name)), pool=hi.length?hi:all;
  const numeric=fix.by!=='name'&&new Set(pool.map(f=>f.name.replace(/\d+/g,'#'))).size===1, no=f=>parseInt(f.track,10)||0, secs=f=>String(f.length||'').split(':').reduce((a,b)=>a*60+(+b||0),0), seen={};
  pool.sort((a,b)=>(fix.by==='no'?no(a)-no(b):0)||a.name.localeCompare(b.name,'en',{numeric}));
  const one=pool.filter(f=>{      // a second copy has the same number and length. Disc in the key: d1t01 and d2t01 are two tracks. Length, because in "s1t01 gd69-06-11" the number found is the date
    const t=f.name.match(/t(\d{1,3})\.mp3$/i)||f.name.match(/[-_](\d{2,3})\.mp3$/i); if(!t) return true;
    const disc=f.name.match(/[ds](\d+)t\d/i), k=(disc?disc[1]+'_':'')+t[1]; const had=seen[k]||=[]; return !had.some(s=>Math.abs(s-secs(f))<3)&&had.push(secs(f));
  }), at=f=>last.indexOf(f.name);
  return [...one.filter(f=>at(f)<0),...one.filter(f=>at(f)>=0).sort((a,b)=>at(a)-at(b))].map(f=>{
    const o=String((by[f.original]||{}).title||''), t=String(f.title||'');
    return {file:f.name,length:f.length,title:name[f.name]||(o&&!rawKey(t).startsWith(rawKey(o))?o:t)||f.name};
  });
}
export {cleanName,canonSong,rawKey,tapeTracks};
