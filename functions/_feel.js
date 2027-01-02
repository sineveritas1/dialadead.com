// How a night felt, from the five numbers behind its orb (build_orbs.py). /orb/match.json holds the five ranks of every full night
// with a recording; /orb/YYYY.json holds the colors and the words. Used by feel_show and match_show in mcp.js.
// Measured, never a mood we claim. Nights known only in part are ranked against each other, so they never match here.
const files=new Map();
const file=(env,url,p)=>{if(!files.has(p)) files.set(p,env.ASSETS.fetch(new URL(p,url)).then(r=>{if(!r.ok) throw new Error(p+' '+r.status);return r.json();}).catch(e=>{files.delete(p);throw e;}));return files.get(p);};
export const ranks=(env,url)=>file(env,url,'/orb/match.json');
// In the order of the ranks and colors. ask: the match_show input, its low answer and its high one.
export const FIVE=[
  {name:'Show length',ask:'show',low:'short',high:'long',say:['a short night','a long night']},
  {name:'Minutes a song',ask:'songs',low:'short',high:'long',say:['short, tight songs','long, stretched-out songs']},
  {name:'Songs that ran together',ask:'flow',low:'separate',high:'together',say:['songs that stood on their own','songs that ran together']},
  {name:'Biggest comeback',ask:'comeback',low:'small',high:'big',say:['songs they were playing every week','a song back from way out']},
  {name:'Jerry or Bobby',ask:'singer',low:'bobby',high:'jerry',say:['a Bobby night','a Jerry night']}];
export async function feelOf(env,url,date){
  const o=(await file(env,url,`/orb/${date.slice(0,4)}.json`))[date]; if(!o) return null;
  const r=(await ranks(env,url))[date], [colors,feel,facts,twin]=o;
  return {feel,colors,...(twin?{twin:twin[0],twinColors:twin[3]}:{}),numbers:FIVE.map((f,i)=>({name:f.name,value:facts[i],...(r&&r[i]!=null?{rank:r[i]}:{}),color:colors[i]}))};
}
// The nights whose five ranks sit closest to this one's: [[date, average gap in points]...]
export async function alike(env,url,date,ok=()=>true){
  const R=await ranks(env,url), a=R[date]; if(!a) return null;
  const have=a.filter(x=>x!=null).length;
  return Object.keys(R).filter(k=>k!==date&&ok(k)).flatMap(k=>{
    let n=0, sum=0; a.forEach((x,i)=>{if(x!=null&&R[k][i]!=null){n++;sum+=Math.abs(x-R[k][i]);}});
    return n===have?[[k,Math.round(sum/n*10)/10]]:[];
  }).sort((x,y)=>x[1]-y[1]||(x[0]<y[0]?-1:1));
}
// Nights on the asked side of every trait, best first. 60 and up is high, 40 and down is low; the order goes by the weakest trait.
export async function withFeel(env,url,want,ok=()=>true){
  const R=await ranks(env,url);
  return Object.keys(R).filter(ok).flatMap(k=>{
    const v=want.map(([i,high])=>R[k][i]==null?-1:high?R[k][i]:100-R[k][i]), low=Math.min(...v);
    return low<60?[]:[[k,low,v.reduce((a,b)=>a+b,0)]];
  }).sort((x,y)=>y[1]-x[1]||y[2]-x[2]||(x[0]<y[0]?-1:1));
}
