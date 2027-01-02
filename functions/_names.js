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
// One line per song: proper title=other spellings. Capitals, punctuation and "&" for
// "and" need no entry. Matches whole cleaned track names (single songs, not medleys).
// build_songs.py reads this table too, so the index and the setlists agree.
const SONG_CANON=(()=>{
  const map={};
  `
A Voice from on High
Acid Test Graduation Announcement
Alabama Getaway
All Along the Watchtower
Alligator
Althea
And We Bid You Goodnight=we bid you goodnight|we bid you good night|and we bid you good night|bid you goodnight
Around and Around
Attics of My Life
Baba O'Riley
Baby What You Want Me to Do
Ballad of a Thin Man
Ballad of Casey Jones
Banana Boat Song (Day-O)=banana boat song|day o
Barbed Wire Whipping Party
Beat It On Down the Line=biodtl|beat it down the line
Beer Barrel Polka=beer barrel polka tuning
Believe It or Not
Bertha
Big Boss Man
Big Boy Pete
Big Railroad Blues
Big River
Bird Song
Black Muddy River
Black Peter
Black Queen
Black Throated Wind
Blackbird
Blow Away
Blue Suede Shoes
Blues for Allah
Born Cross-Eyed
Box of Rain
Broken Arrow
Brokedown Palace
Brown-Eyed Handsome Man
Brown-Eyed Women=brown eyed woman
Built to Last
C.C. Rider=see see rider
California Earthquake
Candyman
Cardboard Cowboy
Casey Jones=casy jones
Cassidy
Caution (Do Not Stop on Tracks)=caution|caution do not step on tracks|do not stop on tracks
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
Comes a Time
Corrina=corinna
Cosmic Charlie
Crazy Fingers
Cream Puff War
Cryptical Envelopment=cryptical envelopement|cryptical
Cryptical Envelopment Reprise=cryptical reprise
Cumberland Blues
Dancing in the Street=dancin in the streets|dancin in the street|dancing in the streets
Dark Hollow
Dark Star
Day Tripper
Days Between=the days between
Deal
Dear Mr. Fantasy=mr fantasy
Death Don't Have No Mercy
Deep Elem Blues=deep elementary blues|deep ellum blues|deep elum blues
Desolation Row
Dire Wolf
Doin' That Rag=doing that rag
Don't Ease Me In
Don't Need Love=i dont need love
Down in the Bottom
Drums=drums continued|drumz|drums bass|rhythm devils
Dupree's Diamond Blues
Early Morning Rain
Easy Answers
Easy to Love You
Easy Wind
El Paso
Estimated Prophet=estimated
Eternity
Eyes of the World=eyes
Far from Me
Feedback
Feel Like a Stranger=feel like a stanger|stranger
Fire on the Mountain=fire|fotm
Foolish Heart
Franklin's Tower=franklins
Friend of the Devil=fotd
From the Heart of Me
Funiculi Funicula=finiculi finicula
Gimme Some Lovin'=gimmie some lovin
Gloria
Goin' Down the Road Feeling Bad=gdtrfb|going down the road feeling bad|goin down the road feelin bad|going down the road feelin bad|goin down the road|going down the road
Good Golly Miss Molly
Good Lovin'=good loving
Good Morning Little Schoolgirl=good morning little school girl|schoolgirl
Gotta Serve Somebody
Greatest Story Ever Told=greatest story
Green, Green Grass of Home
Hard to Handle
He Was a Friend of Mine
He's Gone
Heaven Help the Fool
Hell in a Bucket
Help on the Way=help
Here Comes Sunshine
Hey Bo Diddley
Hey Jude
Hey Jude Reprise=hey jude finale
Hey Little One
Hey Pocky Way=hey pocky a way
Hide Away
High Time
How Long Blues=how long how long blues
I Ain't Superstitious=i aint superstitous
I Fought the Law
I Just Want to Make Love to You
I Know You Rider=ikyr|i know your rider
I Need a Miracle
I Second That Emotion
I Want to Tell You
I Want You
I Will Take You Home
I'll Be Your Baby Tonight
I'm a Hog for You Baby
I'm a King Bee=king bee
I'm a Man
I'm a Road Runner=im a road runner|road runner
I've Been All Around This World=all around this world|been all around this world
If I Had the World to Give
If the Shoe Fits
Iko Iko=iko iko 1|aiko aiko|aiko
In the Midnight Hour=midnight hour
It Hurts Me Too=hurts me too
It Must Have Been the Roses=must have been the roses
It Takes a Lot to Laugh, It Takes a Train to Cry
It's a Man's Man's Man's World=its a mans world|its a mans mans world
It's a Sin=i know its a sin
It's All Over Now=all over now
It's All Over Now, Baby Blue=baby blue
It's All Too Much
Jack-A-Roe=jack a row
Jack Straw
Joey
John Brown
Johnny B. Goode=jb goode
Just a Little Light
Just Like Tom Thumb's Blues=tom thumbs blues|just like tom thumb blues
Kansas City
Katie Mae
Keep On Growing
Keep Your Day Job=day job
Knockin' on Heaven's Door=knocking on heavens door
King Solomon's Marbles
La Bamba
Lazy Lightnin'=lazy lightning
Lazy River Road
Let It Grow
Let Me In
Let Me Sing Your Blues Away
Let the Good Times Roll=good times
Liberty
Lindy
Little Red Rooster
Little Sadie
Long Black Limousine
Looks Like Rain
Loose Lucy
Loser
Lost Sailor
Louie Louie
Lucy in the Sky with Diamonds
Maggie's Farm
Mama Tried
Man of Peace
Man Smart (Woman Smarter)=women are smarter|woman are smarter|man smart women smarter|man smart womans smarter|woman smarter
Mason's Children
Matilda=mathilda
Me and Bobby McGee=bobby mcgee
Me and My Uncle
Mexicali Blues=mexicali
Might as Well
Mind Left Body Jam
Mindbender
Mission in the Rain
Mississippi Half-Step=mississippi half step uptown toodeloo|mississippi half step uptown toodleoo|mississippi half step uptown toodleloo|mississippi half step uptown toodle oo|half step
Mona
Money Money
Monkey and the Engineer=the monkey and the engineer
Morning Dew
Mountain Jam
Mountains of the Moon
Mr. Charlie=mister charlie
My Brother Esau=brother esau
Never Trust a Woman=good times blues
New Minglewood Blues=minglewood blues|minglewood|all new minglewood blues|new new minglewood blues
New Orleans
New Potato Caboose
New Speedway Boogie
Next Time You See Me
Nobody's Fault But Mine=nobodys fault
Nobody's Fault But Mine Jam=nobodys fault jam|nobodys jam
Not Fade Away=nfa
Oh Babe It Ain't No Lie=babe it aint no lie|aint no lie
Oh Boy
Ollin Arageed=ollin arrageed
On the Road Again
One Kind Favor
One More Saturday Night
Operator
Passenger
Peggy-O
Picasso Moon
Playing in the Band=playin|playin in the band
Playing in the Band Jam=playin in the band jam|playin jam|playing jam
Playing in the Band Reprise=playin reprise|playing reprise|playin in the band reprise
Prisoner Blues
Promised Land=the promised land
Queen Jane Approximately
Rain
Ramble On Rose
Revolution
Reuben and Cherise
Rip It Up
Ripple
Rockin' Pneumonia=rockin pneumonia and the boogie woogie flu
Rosalie McFall
Rosemary
Row Jimmy
Run Rudolph Run
Saint of Circumstance=st of circumstance
Salt Lake City
Samba in the Rain
Samson and Delilah=sampson and delilah|samson and deliah
(I Can't Get No) Satisfaction=satisfaction
Saw Mill
Scarlet Begonias=scarlet
Searchin'
Seasons of My Heart=seasons
Seastones=phil and ned
Shakedown Street=shakedown
She Belongs to Me
She's Mine
Ship of Fools
Silver Threads and Golden Needles
Simple Twist of Fate
Sing Me Back Home
Sitting on Top of the World=sittin on top of the world
Slewfoot=ol slewfoot
Slipknot!
Slow Train
Smokestack Lightning=smokestack lightnin
So Many Roads
Space=more space|the other one space|space jam
Spanish Jam
Spoonful
St. Stephen=saint stephen
St. Stephen Jam
Stagger Lee
Stander on the Mountain
Standing on the Corner
Standing on the Moon
Stealin'
Stella Blue
Stronger Than Dirt=stronger than dirt or milkin the turkey
Stuck Inside of Mobile with the Memphis Blues Again=memphis blues|memphis blues again|stuck in mobile with the memphis blues again|stuck inside a mobile with the memphis blues again
Sugar Magnolia
Sugaree
Sunrise
Sunshine Daydream
Supplication
Swing Low, Sweet Chariot
Take Me to the River
Tell It to Me
Tell Mama
Tennessee Jed=tennesse jed|tenessee jed
Terrapin Station=terrapin
That Would Be Something
That's It for the Other One
The Eleven
The Golden Road (To Unlimited Devotion)=golden road|the golden road|golden road to unlimited devotion
The Frozen Logger=frozen logger
The Last Time
The Main Ten=the main ten jam|main ten
The Mighty Quinn (Quinn the Eskimo)=the mighty quinn|quinn the eskimo|mighty quinn
The Music Never Stopped=music never stopped|the music never stops
The Other One=other one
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
Throwing Stones=throwin stones
Till the Morning Comes
To Lay Me Down
Tomorrow Is Forever
Tomorrow Never Knows
Tons of Steel
Touch of Grey=touch of gray
Truckin'=trucking
Turn On Your Love Light=lovelight|turn on your lovelight 1|loveligh
Turn On Your Love Light Jam
U.S. Blues
Unbroken Chain
Uncle John's Band=ujb
Victim or the Crime
Viola Lee Blues
Visions of Johanna
Wake Up Little Susie
Walking the Dog=walkin the dog
Walkin' Blues=walking blues
Wang Dang Doodle
Wave That Flag
Wave to the Wind
Way to Go Home=long way to go home
We Can Run=we can run but we cant hide
Weather Report Suite
Weather Report Suite Part 1=wrs part 1|weather report suite part i|weather report suite part one
Weather Report Suite Prelude=weather report prelude|wrs prelude
Werewolves of London
West L.A. Fadeaway
Wharf Rat
What's Going On
What's Become of the Baby
When I Paint My Masterpiece=masterpiece
When Push Comes to Shove
Who Do You Love
Why Don't We Do It in the Road
William Tell
Willie and the Hand Jive=hand jive
Winin' Boy Blues
Workingman's Blues=workin man blues
You Ain't Woman Enough
You Don't Have to Ask
You Don't Love Me
You See a Broken Heart
You Win Again
`.trim().split('\n').forEach(l=>{const [n,a]=l.split('=');[n,...(a||'').split('|')].forEach(x=>{const k=rawKey(x);if(k) map[k]=n;});});
  return map;
})();
function rawKey(s){return String(s).toLowerCase().replace(/&/g,'and').replace(/[^a-z0-9]/g,'');}
function canonSong(s){
  s=String(s).replace(/^(e\d?|encore)\s*:\s*/i,'');   // "E: U.S. Blues"
  const k=rawKey(s);
  return !s.includes('>')&&Object.hasOwn(SONG_CANON,k)?SONG_CANON[k]:s;   // "X > Jam" is two things
}
export {cleanName,canonSong,rawKey};
