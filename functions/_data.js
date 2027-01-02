// The open tables (datasets/*.csv, listed in datasets/index.json by build_data.py), a few rows at a time. Used by dead_data in mcp.js.
const files=new Map();
const file=(env,url,p,as)=>{if(!files.has(p)) files.set(p,env.ASSETS.fetch(new URL(p,url)).then(r=>{if(!r.ok) throw new Error(p+' '+r.status);return r[as]();}).catch(e=>{files.delete(p);throw e;}));return files.get(p);};
export const tables=(env,url)=>file(env,url,'/datasets/index.json','json');
export const csvText=(env,url,name)=>file(env,url,`/datasets/${name}.csv`,'text');
const val=x=>x!==''&&/^-?\d+(?:\.\d+)?$/.test(x)?+x:x;
export function split(l){                              // one CSV line; our files have no line breaks inside a cell
  if(!l.includes('"')) return l.split(',');
  const out=[]; let c='', q=false;
  for(let i=0;i<l.length;i++){const x=l[i];if(q){if(x!=='"') c+=x;else if(l[i+1]==='"'){c+=x;i++;}else q=false;}else if(x==='"') q=true;else if(x===','){out.push(c);c='';}else c+=x;}
  out.push(c); return out;
}
// Lines are filtered as text first, so only the rows that could match are split.
export async function rows(env,url,t,{find,year,sort,desc,limit,offset}){
  const lines=(await csvText(env,url,t.table)).split('\n').slice(1).filter(Boolean), words=String(find||'').toLowerCase().split(/\s+/).filter(Boolean);
  const day=/(?:^|,)(1\d{3})-\d\d-\d\d(?=,|$)/g, in_=l=>!year||[...l.matchAll(day)].some(m=>m[1]===String(year));
  let hit=lines.filter(l=>in_(l)&&(!words.length||(x=>words.every(w=>x.includes(w)))(l.toLowerCase())));
  const total=hit.length, i=sort?t.columns.indexOf(sort):-1;
  // Nights known only in part come last: one date holds 19 hours of studio tape, and it isn't the longest show.
  const p=t.columns.indexOf('known');
  if(i>=0) hit=hit.map(l=>{const c=split(l);return [val(c[i]),l,+(c[p]==='part')];}).sort(([a,,x],[b,,y])=>x-y||(a===b?0:a===''?1:b===''?-1:(a<b?-1:1)*(desc?-1:1))).map(x=>x[1]);
  return {total,rows:hit.slice(offset,offset+limit).map(l=>split(l).map(val))};
}
