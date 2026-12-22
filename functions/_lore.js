// How Deadheads talk about shows, as date ranges, so "Europe '72" or "Pigpen era"
// finds something. Eras follow who was on keyboards.
const ERAS=[
  ['1965-01-01','1968-11-22','Pigpen'],
  ['1968-11-23','1970-01-30','Pigpen and Tom Constanten'],
  ['1970-01-31','1971-10-18','Pigpen'],
  ['1971-10-19','1972-06-17','Keith Godchaux and Pigpen'],
  ['1972-06-18','1979-02-17','Keith Godchaux'],
  ['1979-02-18','1990-07-23','Brent Mydland'],
  ['1990-07-24','1995-12-31','Vince Welnick']];
export const era=d=>(ERAS.find(e=>d>=e[0]&&d<=e[1])||[])[2]||'';

// [pattern, from, to, name shown on the show ('' = only for finding)]
const TALK=[
  [/\beurope(?:an)?(?: tour)?(?: of)? '?(?:19)?72\b|'?\b(?:19)?72 europe(?:an)?(?: tour)?\b/,'1972-04-07','1972-05-26',"Europe '72"],
  [/\b(?:the )?wall of sound\b/,'1974-03-23','1974-10-20','Wall of Sound'],
  [/\bwoodstock\b/,'1969-08-16','1969-08-16','Woodstock'],
  [/\blive\/dead\b/,'1969-02-27','1969-03-02','Live/Dead run'],
  [/\bsunshine daydream\b/,'1972-08-27','1972-08-27','Sunshine Daydream'],
  [/\bsummer jam\b/,'1973-07-27','1973-07-28','Watkins Glen Summer Jam'],
  [/\b(?:closing of winterland|winterland closing)\b/,'1978-12-31','1978-12-31','Closing of Winterland'],
  [/\b(?:formerly the )?warlocks\b/,'1989-10-08','1989-10-09','Formerly the Warlocks'],
  [/^(?:the |their )?(?:very )?(?:last|final) (?:ever )?(?:grateful dead )?(?:show|concert)(?: ever)?$/,'1995-07-09','1995-07-09','Final show'],
  [/\bpig ?pen(?:'s)?(?: era| years| days)?\b/,'1965-01-01','1972-06-17',''],
  [/\b(?:tom constanten|constanten)(?: era| years)?\b/,'1968-11-23','1970-01-30',''],
  [/\bkeith(?: godchaux)?(?: (?:and|&) donna)?(?: era| years)?\b|\bdonna(?: era| years)\b/,'1971-10-19','1979-02-17',''],
  [/\bbrent(?: mydland)?(?: era| years)?\b/,'1979-04-22','1990-07-23',''],
  [/\bvince(?: welnick)?(?: era| years)?\b/,'1990-09-07','1995-07-09','']];
export const knownAs=d=>TALK.filter(t=>t[3]&&d>=t[1]&&d<=t[2]).map(t=>t[3]);
// Pulls such phrases out of a query: {rest, ranges:[[from,to]...]}
export function talk(q){
  const ranges=[];
  for(const [re,a,b] of TALK) q=q.replace(re,()=>{ranges.push([a,b]);return ' ';});
  return {rest:q,ranges};
}
export const SEASON={spring:[3,4,5],summer:[6,7,8],fall:[9,10,11],autumn:[9,10,11],winter:[12,1,2]};
