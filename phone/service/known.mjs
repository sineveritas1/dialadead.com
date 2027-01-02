// The questions Deadheads ask most, answered by hand. Each one is in the site's own history files (history/*.json).
// [what was asked, what Bertha says]. First match wins.
const J='(?:jerry|garcia)', DIE='(?:die[ds]?|death|dead|pass(?:ed)?(?: away)?)';
export const KNOWN=[
  [`when.*${J}.*${DIE}|what year.*${J}.*${DIE}|how.*${J}.*${DIE}|${J} die`,'Jerry passed on August ninth, nineteen ninety-five. His last show with the band was July ninth, at Soldier Field in Chicago.'],
  [`pig ?pen.*${DIE}`,'Pigpen died on March eighth, nineteen seventy-three. His last show was at the Hollywood Bowl, the June before.'],
  [`brent.*${DIE}`,'Brent died on July twenty-sixth, nineteen ninety.'],
  [`keith.*${DIE}`,'Keith died on July twenty-third, nineteen eighty, a little over a year after he left the band.'],
  [`(?:bob(?:by)?|weir)\\b.*${DIE}`,'Bobby died in January of twenty twenty-six.'],
  [`phil.*${DIE}|lesh.*${DIE}`,'Phil died in twenty twenty-four.'],
  ['when.*brent.*join|brent.*join','Brent joined in April of nineteen seventy-nine, taking over from Keith and Donna.'],
  ['keith.*join','Keith Godchaux joined in nineteen seventy-one. His wife Donna Jean came in on vocals early the next year.'],
  ['donna.*join','Donna Jean joined early in nineteen seventy-two, a few months after Keith.'],
  ['vince.*join|after brent','Vince Welnick took over the keyboards in nineteen ninety, with Bruce Hornsby sitting in to help him along.'],
  ['(?:keyboard|piano|organ).*(?:players?|who|all)|all the keyboard','There were quite a few. Pigpen, Tom Constanten, Keith Godchaux, Brent Mydland and Vince Welnick, with Bruce Hornsby sitting in.'],
  ['(?:get|got|come|came|pick|chose|choose|where).*\\bname\\b|\\bname\\b.*(?:come|from|mean)|why.*called','Jerry opened a Funk and Wagnalls dictionary, and there it was. Grateful dead.'],
  ['(?:before|first|original).*(?:called|name)|warlocks','They started out in nineteen sixty-five as the Warlocks. They changed the name that same year.'],
  ['last song','The last song they ever played was Box of Rain, at Soldier Field, on July ninth, nineteen ninety-five.'],
  ['last (?:show|concert)|final (?:show|concert)','The last one was July ninth, nineteen ninety-five, at Soldier Field in Chicago.'],
  ['egypt|pyramid','They sure did play there. Three nights by the pyramids at Giza, in September of nineteen seventy-eight.'],
  ['sound (?:man|guy|engineer)|who (?:was|is) (?:bear|owsley)','That was Owsley Stanley. Everybody called him Bear. He had a big hand in the Wall of Sound.'],
  ['(?:who (?:was|were|is|are)(?: in)?|members of|lineup).*\\bband\\b$|who (?:was|were) the grateful dead','It started with Jerry, Bobby, Phil, Pigpen and Billy. Mickey came along a little later, and then the keyboard players, one after another.'],
  ['mickey.*(?:leave|left|quit)','Mickey stepped away early in nineteen seventy-one, and came back a few years later.'],
].map(([q,a])=>[new RegExp(q),a]);
